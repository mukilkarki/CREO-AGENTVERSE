import logging
import json
import re
import uuid

from fastapi import APIRouter, Cookie, Depends, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import intelligence, providers, schemas
from .config import get_settings
from .database import get_db
from .errors import ApiError
from .models import ActivityLog, Agent, Conversation, Message, User, now
from .security import (COOKIE, current_user, end_session, hash_password, limiter,
                       start_session, verify_password)
from .seed import seed_agents

log = logging.getLogger("agentverse")
app = FastAPI(title="CREO AGENTVERSE API", version="0.1.0")
api = APIRouter(prefix="/api/v1")


def error(status: int, code: str, message: str, details: dict | None = None) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message, "details": details or {}}}, status)


@app.exception_handler(ApiError)
def _api_error(_: Request, exc: ApiError):
    return error(exc.status, exc.code, exc.message, exc.details)


@app.exception_handler(RequestValidationError)
def _invalid(_: Request, exc: RequestValidationError):
    # Never echo submitted values back: they may contain passwords.
    fields = {".".join(str(p) for p in e["loc"][1:]): e["msg"] for e in exc.errors()}
    return error(422, "invalid_input", "Check the highlighted fields.", {"fields": fields})


@app.middleware("http")
async def csrf_guard(request: Request, call_next):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin = request.headers.get("origin")
        if request.headers.get("x-requested-with") != "agentverse" or (
                origin and origin.rstrip("/") not in get_settings().origins):
            return error(403, "csrf_rejected", "Request origin is not allowed.")
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    return response


def record(db: Session, user_id: uuid.UUID, event: str, description: str,
           agent_id: uuid.UUID | None = None, **meta) -> None:
    db.add(ActivityLog(user_id=user_id, agent_id=agent_id, event_type=event,
                       description=description, meta=meta))


# ---------- authentication ----------
@api.get("/auth/status")
def auth_status(db: Session = Depends(get_db)):
    mode = get_settings().registration_mode
    has_user = db.scalar(select(func.count()).select_from(User)) > 0
    return {"registration_open": mode == "open" or (mode == "first_user" and not has_user)}


@api.post("/auth/register", response_model=schemas.UserOut, status_code=201)
def register(body: schemas.Register, request: Request, response: Response, db: Session = Depends(get_db)):
    limiter.check(f"register:{request.client.host if request.client else '?'}", 5)
    # Serialise registrations so two requests cannot both become "the first user".
    db.execute(text("select pg_advisory_xact_lock(727001)"))
    if not auth_status(db)["registration_open"]:
        raise ApiError(403, "registration_closed", "Registration is closed on this server.")
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise ApiError(409, "email_taken", "An account with this email already exists.")
    user = User(email=email, name=body.name, password_hash=hash_password(body.password))
    db.add(user)
    db.flush()
    seed_agents(db, user)
    record(db, user.id, "user.registered", "Account created")
    start_session(db, user, response)
    db.commit()
    return user


@api.post("/auth/login", response_model=schemas.UserOut)
def login(body: schemas.Login, response: Response, db: Session = Depends(get_db)):
    email = body.email.lower()
    limiter.check(f"login:{email}", 5)
    user = db.scalar(select(User).where(User.email == email))
    if not verify_password(user.password_hash if user else None, body.password):
        raise ApiError(401, "bad_credentials", "Email or password is incorrect.")
    start_session(db, user, response)
    record(db, user.id, "user.login", "Signed in")
    db.commit()
    return user


@api.post("/auth/logout", status_code=204)
def logout(response: Response, db: Session = Depends(get_db),
           token: str | None = Cookie(default=None, alias=COOKIE)):
    end_session(db, token, response)
    db.commit()


@api.get("/auth/me", response_model=schemas.UserOut)
def me(user: User = Depends(current_user)):
    return user


# ---------- agents ----------
def owned_agent(db: Session, user: User, agent_id: uuid.UUID) -> Agent:
    agent = db.get(Agent, agent_id)
    if not agent or agent.user_id != user.id:
        raise ApiError(404, "not_found", "Agent not found.")
    return agent


def unique_slug(db: Session, user: User, name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:80] or "agent"
    taken = set(db.scalars(select(Agent.slug).where(Agent.user_id == user.id)))
    slug, n = base, 2
    while slug in taken:
        slug, n = f"{base}-{n}", n + 1
    return slug


def save_agent(db: Session, user: User, agent: Agent, event: str) -> Agent:
    db.add(agent)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise ApiError(409, "conflict", "That agent could not be saved. Try again.")
    record(db, user.id, event, f"{agent.name}: {event.split('.')[1]}", agent.id)
    db.commit()
    return agent


@api.get("/agents", response_model=list[schemas.AgentOut])
def list_agents(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(Agent).where(Agent.user_id == user.id).order_by(Agent.created_at, Agent.name)).all()


@api.post("/agents", response_model=schemas.AgentOut, status_code=201)
def create_agent(body: schemas.AgentIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    agent = Agent(user_id=user.id, slug=unique_slug(db, user, body.name), **body.model_dump())
    return save_agent(db, user, agent, "agent.created")


@api.get("/agents/{agent_id}", response_model=schemas.AgentOut)
def get_agent(agent_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return owned_agent(db, user, agent_id)


@api.patch("/agents/{agent_id}", response_model=schemas.AgentOut)
def update_agent(agent_id: uuid.UUID, body: schemas.AgentPatch,
                 user: User = Depends(current_user), db: Session = Depends(get_db)):
    agent = owned_agent(db, user, agent_id)
    for key, value in body.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(agent, key, value)
    return save_agent(db, user, agent, "agent.updated")


@api.post("/agents/{agent_id}/duplicate", response_model=schemas.AgentOut, status_code=201)
def duplicate_agent(agent_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    source = owned_agent(db, user, agent_id)
    data = schemas.AgentOut.model_validate(source).model_dump(exclude={"id", "slug", "updated_at"})
    data["name"] = f"{source.name[:72]} (copy)"
    agent = Agent(user_id=user.id, slug=unique_slug(db, user, data["name"]), **data)
    return save_agent(db, user, agent, "agent.duplicated")


@api.delete("/agents/{agent_id}", status_code=204)
def delete_agent(agent_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    agent = owned_agent(db, user, agent_id)
    record(db, user.id, "agent.deleted", f"{agent.name}: deleted")
    db.delete(agent)
    db.commit()


# ---------- chat ----------
@api.post("/agents/{agent_id}/execute")
def execute(agent_id: uuid.UUID, body: schemas.Execute,
            user: User = Depends(current_user), db: Session = Depends(get_db)):
    limiter.check(f"chat:{user.id}", get_settings().chat_rate_per_minute)
    agent = owned_agent(db, user, agent_id)
    if agent.status != "active":
        raise ApiError(409, "agent_inactive", f"{agent.name} is {agent.status}. Activate it first.")

    conversation = None
    history: list[Message] = []
    limits = schemas.Limits(**agent.configuration)
    if body.conversation_id:
        conversation = db.get(Conversation, body.conversation_id)
        if not conversation or conversation.user_id != user.id or conversation.agent_id != agent.id:
            raise ApiError(404, "not_found", "Conversation not found.")
        if limits.history_limit:
            history = list(db.scalars(select(Message).where(Message.conversation_id == conversation.id)
                                      .order_by(Message.created_at.desc()).limit(limits.history_limit)))[::-1]

    system = "\n\n".join(p for p in (
        agent.system_prompt, f"Role: {agent.role}" if agent.role else "", f"Personality: {agent.personality}" if agent.personality else "") if p)
    prompt = [{"role": "system", "content": system}] if system else []
    prompt += [{"role": m.role, "content": m.content} for m in history]
    sources = intelligence.retrieve(body.message, limits.knowledge, limits.retrieval_count)
    content = body.message
    if sources:
        prompt.insert(0, {"role": "system", "content":
                          "Use the supplied reference excerpts when relevant. Cite their document and chunk numbers."})
        content = ("Reference excerpts (document and chunk numbers):\n"
                   + json.dumps(sources, ensure_ascii=False)
                   + "\n\nUser question:\n" + body.message)
    prompt.append({"role": "user", "content": content})

    provider_id, model = intelligence.route(agent.model_provider, agent.model_name,
                                            body.provider, body.message, limits)
    # Reuse is opt-in and restricted to zero-temperature requests.
    cache_enabled = limits.cache_seconds > 0 and agent.temperature == 0
    key = intelligence.completion_key([str(user.id), str(agent.id), provider_id, model,
                                       prompt, agent.temperature, limits.max_tokens, limits.cache_seconds])
    result = intelligence.completion_cache.get(key) if cache_enabled else None
    cache_hit = result is not None
    asked_at = now()
    db.commit()  # release the database connection while the model is thinking

    try:
        if result is None:
            result = providers.complete(provider_id, model, prompt, agent.temperature,
                                        limits.max_tokens, limits.timeout_seconds)
            if cache_enabled:
                intelligence.completion_cache.put(key, result, limits.cache_seconds)
    except providers.ProviderError as exc:
        record(db, user.id, "chat.failed", f"{agent.name}: {exc.message}", agent.id,
               provider=provider_id, code=exc.code)
        db.commit()
        others = [p.id for p in providers.registry().values() if p.configured and p.id != provider_id]
        raise ApiError(502, exc.code, exc.message, {"other_providers": others})

    if not conversation:
        conversation = Conversation(user_id=user.id, agent_id=agent.id, title=body.message[:80])
        db.add(conversation)
        db.flush()
    else:
        conversation = db.merge(conversation)
        conversation.updated_at = now()
    usage = {"provider": provider_id, "model": result.model, "prompt_tokens": 0 if cache_hit else result.prompt_tokens,
             "completion_tokens": 0 if cache_hit else result.completion_tokens,
             "cache_hit": cache_hit, "retrieved_chunks": len(sources),
             "duration_ms": int((now() - asked_at).total_seconds() * 1000)}
    question = Message(conversation_id=conversation.id, role="user", content=body.message, created_at=asked_at)
    answer = Message(conversation_id=conversation.id, role="assistant", content=result.text, meta=usage)
    db.add_all([question, answer])
    record(db, user.id, "chat.completed", f"{agent.name} replied", agent.id, **usage)
    db.commit()
    return {"conversation_id": conversation.id,
            "messages": [schemas.MessageOut.model_validate(m) for m in (question, answer)]}


@api.get("/agents/{agent_id}/conversations", response_model=list[schemas.ConversationOut])
def conversations(agent_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    owned_agent(db, user, agent_id)
    return db.scalars(select(Conversation).where(Conversation.agent_id == agent_id)
                      .order_by(Conversation.updated_at.desc()).limit(50)).all()


@api.get("/conversations/{conversation_id}/messages", response_model=list[schemas.MessageOut])
def messages(conversation_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    conversation = db.get(Conversation, conversation_id)
    if not conversation or conversation.user_id != user.id:
        raise ApiError(404, "not_found", "Conversation not found.")
    return db.scalars(select(Message).where(Message.conversation_id == conversation_id)
                      .order_by(Message.created_at)).all()


# ---------- models, activity, dashboard, health ----------
@api.get("/providers")
def list_providers(_: User = Depends(current_user)):
    return [{"id": p.id, "label": p.label, "configured": p.configured, "default_model": p.default_model}
            for p in providers.registry().values()]


@api.get("/providers/{provider_id}/models")
def provider_models(provider_id: str, user: User = Depends(current_user)):
    """A real call to the provider, so it doubles as the availability check."""
    limiter.check(f"models:{user.id}", 10)
    try:
        return {"models": providers.list_models(provider_id)}
    except providers.ProviderError as exc:
        raise ApiError(502, exc.code, exc.message)


@api.get("/activity", response_model=list[schemas.ActivityOut])
def activity(agent_id: uuid.UUID | None = None, q: str = "", limit: int = 50,
             user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(ActivityLog).where(ActivityLog.user_id == user.id)
    if agent_id:
        query = query.where(ActivityLog.agent_id == agent_id)
    if q:
        query = query.where(ActivityLog.description.icontains(q[:100], autoescape=True))
    return db.scalars(query.order_by(ActivityLog.created_at.desc()).limit(max(1, min(limit, 200)))).all()


@api.get("/dashboard")
def dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)):
    def count(*where):
        return db.scalar(select(func.count()).where(*where))

    token_sum = lambda key: func.coalesce(func.sum(Message.meta[key].as_integer()), 0)
    mine = Conversation.user_id == user.id
    prompt_tokens, completion_tokens = db.execute(
        select(token_sum("prompt_tokens"), token_sum("completion_tokens"))
        .select_from(Message).join(Conversation).where(mine)).one()
    return {
        "total_agents": count(Agent.user_id == user.id),
        "active_agents": count(Agent.user_id == user.id, Agent.status == "active"),
        "conversations": count(mine),
        "replies": count(ActivityLog.user_id == user.id, ActivityLog.event_type == "chat.completed"),
        "failures": count(ActivityLog.user_id == user.id, ActivityLog.event_type == "chat.failed"),
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "configured_providers": [p.label for p in providers.registry().values() if p.configured],
    }


@api.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("select 1"))
    except Exception:
        log.exception("database health check failed")
        return error(503, "database_unavailable", "Database is unreachable.")
    return {"status": "ok", "database": "ok"}


app.include_router(api)
