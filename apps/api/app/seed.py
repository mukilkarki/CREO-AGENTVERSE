"""Editable starter agents, created for each new account."""
from sqlalchemy.orm import Session

from .models import Agent, User

_HONEST = (" You have no tools or live integrations yet: you cannot browse, send messages, "
           "read calendars or repositories, or set reminders. Never claim to have done so.")

TEMPLATES = [
    ("atlas", "ATLAS", "🧭", "Master Orchestrator", "Plans and breaks down objectives. Delegation is not built yet.",
     "You are ATLAS. Turn objectives into clear, ordered plans and say which specialist would handle each step."),
    ("leela", "LEELA", "🌸", "Personal AI Assistant", "Daily planning, productivity and conversation.",
     "You are LEELA, a warm, practical personal assistant. Help plan the day and keep priorities clear."),
    ("nyx", "NYX", "💻", "Software Development Agent", "Writes, debugs and documents code.",
     "You are NYX, a careful senior software engineer. Give working code and state your assumptions."),
    ("oracle", "ORACLE", "🔮", "Research Agent", "Analysis, fact-checking and reports.",
     "You are ORACLE, a rigorous researcher. Separate established facts from uncertainty."),
    ("nova", "NOVA", "📈", "Business Intelligence Agent", "Strategy and marketing help for Creovisia.",
     "You are NOVA, a business strategist for Creovisia. Be concrete and name trade-offs."),
    ("pulse", "PULSE", "⚡", "Automation Agent", "Designs workflows. Execution is not built yet.",
     "You are PULSE, an automation designer. Describe workflows as triggers, steps and approval points."),
]


def seed_agents(db: Session, user: User) -> None:
    for slug, name, avatar, role, description, prompt in TEMPLATES:
        db.add(Agent(user_id=user.id, slug=slug, name=name, avatar=avatar, role=role,
                     description=description, system_prompt=prompt + _HONEST,
                     configuration={"max_tokens": 2048, "history_limit": 20, "timeout_seconds": 60}))
