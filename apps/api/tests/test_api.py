"""Runs against a real PostgreSQL database. Only the model provider's HTTP reply is stubbed."""
import json
import os

os.environ.update(
    DATABASE_URL=os.getenv("TEST_DATABASE_URL",
                           "postgresql+psycopg://postgres:postgres@localhost:5432/agentverse_test"),
    REGISTRATION_MODE="open", COOKIE_SECURE="false", GEMINI_API_KEY="test-key", GROQ_API_KEY="",
)

import httpx
import pytest
from fastapi.testclient import TestClient

from app import providers
from app.database import engine
from app.main import app
from app.models import Base
from app.security import limiter

HEADERS = {"X-Requested-With": "agentverse"}
seen: list[dict] = []
reply = {"status": 200}


def handler(request: httpx.Request) -> httpx.Response:
    seen.append(json.loads(request.content))
    if reply["status"] != 200:
        return httpx.Response(reply["status"])
    return httpx.Response(200, json={"model": "stub-model",
                                     "choices": [{"message": {"content": "stub reply"}}],
                                     "usage": {"prompt_tokens": 7, "completion_tokens": 3}})


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    limiter.reset()
    seen.clear()
    reply["status"] = 200
    monkeypatch.setattr(providers, "_transport", lambda: httpx.MockTransport(handler))


def signup(email="a@example.com") -> TestClient:
    client = TestClient(app, headers=HEADERS)
    res = client.post("/api/v1/auth/register",
                      json={"email": email, "name": "A", "password": "long-enough-pass"})
    assert res.status_code == 201, res.text
    return client


def agent_id(client, slug="leela"):
    return next(a["id"] for a in client.get("/api/v1/agents").json() if a["slug"] == slug)


def test_register_login_logout():
    client = signup()
    assert client.get("/api/v1/auth/me").json()["email"] == "a@example.com"
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401
    bad = client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "wrong-password"})
    assert bad.status_code == 401
    good = client.post("/api/v1/auth/login", json={"email": "A@example.com", "password": "long-enough-pass"})
    assert good.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 200


def test_first_user_mode_closes_registration(monkeypatch):
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "registration_mode", "first_user")
    signup()
    res = TestClient(app, headers=HEADERS).post(
        "/api/v1/auth/register", json={"email": "b@example.com", "name": "B", "password": "long-enough-pass"})
    assert res.status_code == 403


def test_validation_does_not_echo_password():
    res = TestClient(app, headers=HEADERS).post(
        "/api/v1/auth/register", json={"email": "a@example.com", "name": "A", "password": "short"})
    assert res.status_code == 422 and "short\"" not in res.text


def test_csrf_header_and_origin_required():
    body = {"email": "a@example.com", "password": "x"}
    assert TestClient(app).post("/api/v1/auth/login", json=body).status_code == 403
    res = TestClient(app, headers={**HEADERS, "Origin": "https://evil.example"}).post(
        "/api/v1/auth/login", json=body)
    assert res.status_code == 403


def test_templates_and_agent_lifecycle():
    client = signup()
    assert {a["slug"] for a in client.get("/api/v1/agents").json()} == {
        "atlas", "leela", "nyx", "oracle", "nova", "pulse"}
    created = client.post("/api/v1/agents", json={"name": "My Helper", "temperature": 0.2}).json()
    assert created["slug"] == "my-helper"
    url = f"/api/v1/agents/{created['id']}"
    assert client.patch(url, json={"status": "paused"}).json()["status"] == "paused"
    blocked = client.post(url + "/execute", json={"message": "hi"})
    assert blocked.json()["error"]["code"] == "agent_inactive"
    assert client.post(url + "/duplicate").status_code == 201
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


def test_chat_persists_history_and_usage():
    client = signup()
    url = f"/api/v1/agents/{agent_id(client)}/execute"
    first = client.post(url, json={"message": "first"}).json()
    client.post(url, json={"message": "second", "conversation_id": first["conversation_id"]})
    assert [m["role"] for m in seen[-1]["messages"]] == ["system", "user", "assistant", "user"]
    stored = client.get(f"/api/v1/conversations/{first['conversation_id']}/messages").json()
    assert [m["content"] for m in stored] == ["first", "stub reply", "second", "stub reply"]
    stats = client.get("/api/v1/dashboard").json()
    assert (stats["replies"], stats["prompt_tokens"], stats["completion_tokens"]) == (2, 14, 6)


def test_provider_failure_is_explicit_and_saves_nothing():
    client = signup()
    reply["status"] = 429
    res = client.post(f"/api/v1/agents/{agent_id(client)}/execute", json={"message": "hi"})
    assert res.status_code == 502 and "quota" in res.json()["error"]["message"]
    assert client.get("/api/v1/dashboard").json()["conversations"] == 0
    assert client.get("/api/v1/activity", params={"q": "quota"}).json()[0]["event_type"] == "chat.failed"


def test_unconfigured_provider():
    client = signup()
    res = client.post(f"/api/v1/agents/{agent_id(client)}/execute",
                      json={"message": "hi", "provider": "groq"})
    assert res.json()["error"]["code"] == "provider_unconfigured"
    assert res.json()["error"]["details"]["other_providers"] == ["gemini"]


def test_users_cannot_reach_each_others_data():
    alice, bob = signup(), signup("b@example.com")
    aid = agent_id(alice)
    cid = alice.post(f"/api/v1/agents/{aid}/execute", json={"message": "secret"}).json()["conversation_id"]
    assert bob.get(f"/api/v1/agents/{aid}").status_code == 404
    assert bob.patch(f"/api/v1/agents/{aid}", json={"name": "x"}).status_code == 404
    assert bob.delete(f"/api/v1/agents/{aid}").status_code == 404
    assert bob.post(f"/api/v1/agents/{aid}/execute", json={"message": "x"}).status_code == 404
    assert bob.get(f"/api/v1/conversations/{cid}/messages").status_code == 404
    assert bob.post(f"/api/v1/agents/{agent_id(bob)}/execute",
                    json={"message": "x", "conversation_id": cid}).status_code == 404
    assert bob.get("/api/v1/activity", params={"agent_id": aid}).json() == []


def test_login_rate_limit():
    client = TestClient(app, headers=HEADERS)
    body = {"email": "a@example.com", "password": "nope"}
    codes = [client.post("/api/v1/auth/login", json=body).status_code for _ in range(6)]
    assert codes == [401] * 5 + [429]


def test_knowledge_and_completion_cache():
    client = signup()
    agent = client.post("/api/v1/agents", json={
        "name": "Reference agent", "temperature": 0,
        "configuration": {"knowledge": ["The launch date is Monday.", "The office is in Paris."],
                          "cache_seconds": 60, "retrieval_count": 1}
    }).json()
    url = f"/api/v1/agents/{agent['id']}/execute"
    first = client.post(url, json={"message": "launch date"})
    assert first.status_code == 200
    assert "Monday" in seen[-1]["messages"][-1]["content"]
    assert "Paris" not in seen[-1]["messages"][-1]["content"]
    second = client.post(url, json={"message": "launch date"})
    assert second.status_code == 200
    assert len(seen) == 1
    assert second.json()["messages"][1]["meta"]["cache_hit"] is True
