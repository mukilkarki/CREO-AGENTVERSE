import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

ProviderId = Literal["gemini", "groq", "openrouter", "ollama", "custom"]
Status = Literal["active", "paused", "archived"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Register(Strict):
    email: EmailStr
    name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=10, max_length=128)


class Login(Strict):
    email: EmailStr
    password: str = Field(max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    email: str
    name: str


class Limits(Strict):
    max_tokens: int = Field(default=2048, ge=64, le=32000)
    history_limit: int = Field(default=20, ge=0, le=100)
    timeout_seconds: int = Field(default=60, ge=5, le=120)
    knowledge: list[Annotated[str, Field(max_length=12000)]] = Field(default_factory=list, max_length=50)
    retrieval_count: int = Field(default=3, ge=0, le=10)
    cache_seconds: int = Field(default=0, ge=0, le=3600)
    route_provider: ProviderId | None = None
    route_model: str = Field(default="", max_length=200)
    route_min_chars: int = Field(default=2000, ge=1, le=20000)


class AgentIn(Strict):
    name: str = Field(min_length=1, max_length=80)
    avatar: str = Field(default="🤖", max_length=8)
    description: str = Field(default="", max_length=500)
    role: str = Field(default="", max_length=120)
    system_prompt: str = Field(default="", max_length=20000)
    personality: str = Field(default="", max_length=2000)
    model_provider: ProviderId = "gemini"
    model_name: str = Field(default="", max_length=200)
    temperature: float = Field(default=0.7, ge=0, le=2)
    status: Status = "active"
    configuration: Limits = Field(default_factory=Limits)


class AgentPatch(Strict):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    avatar: str | None = Field(default=None, max_length=8)
    description: str | None = Field(default=None, max_length=500)
    role: str | None = Field(default=None, max_length=120)
    system_prompt: str | None = Field(default=None, max_length=20000)
    personality: str | None = Field(default=None, max_length=2000)
    model_provider: ProviderId | None = None
    model_name: str | None = Field(default=None, max_length=200)
    temperature: float | None = Field(default=None, ge=0, le=2)
    status: Status | None = None
    configuration: Limits | None = None


class AgentOut(AgentIn):
    model_config = ConfigDict(from_attributes=True, extra="ignore")
    id: uuid.UUID
    slug: str
    updated_at: datetime


class Execute(Strict):
    message: str = Field(min_length=1, max_length=20000)
    conversation_id: uuid.UUID | None = None
    # One-off override, used to retry on another provider after a failure.
    provider: ProviderId | None = None


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    role: str
    content: str
    meta: dict
    created_at: datetime


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    agent_id: uuid.UUID
    title: str
    updated_at: datetime


class ActivityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    agent_id: uuid.UUID | None
    event_type: str
    description: str
    meta: dict
    created_at: datetime
