# CREO AGENTVERSE

Build Agents. Connect Everything. Automate Intelligently. (Creovisia)

## What works in this release (core slice)
- Register, sign in, sign out
- Command Center with real counts and recent activity
- Six editable starter agents
- Agent Studio: create, edit, duplicate, pause, archive, delete, chat, view logs
- Chat with saved history, through Gemini, Groq, OpenRouter, remote Ollama or any OpenAI-compatible API
- Provider check, explicit errors, one-click retry on another configured provider
- Activity log with search; desktop and phone layouts

## Not built yet
ATLAS delegation (LangGraph), MCP Hub, tools and permissions, approvals, persistent memory,
workflows. Agent reference retrieval and response caching are available in Agent Studio. ATLAS currently only chats and plans. shadcn/ui is not used; the few components are plain Tailwind.

## Run locally
Needs Python 3.12+, Node 20.9+ and PostgreSQL 14+.

    cd apps/api
    python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r requirements-dev.txt
    cp ../../.env.example .env                        # then edit it
    alembic upgrade head
    uvicorn app.main:app --reload

    cd apps/web          # second terminal
    npm install
    npm run dev          # http://localhost:3000

## Get a free model key
Create a Gemini API key in Google AI Studio (https://aistudio.google.com), put it in `GEMINI_API_KEY`
in `apps/api/.env`, restart the API, then open Models and press "Test connection".
If the model name is rejected, set `GEMINI_MODEL` to one from the agent form's model list.

## Tests
    createdb agentverse_test
    cd apps/api && TEST_DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/agentverse_test pytest

The tests DROP all tables in the test database. They stub the model provider's reply.

## Deploy (not done or verified yet)
1. Push this folder to a GitHub repository.
2. Neon: create a free project and copy its connection string.
3. Render: New > Web Service > your repo.
   - Root directory: `apps/api`
   - Build: `pip install -r requirements.txt`
   - Start: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Environment: `DATABASE_URL`, `GEMINI_API_KEY`, `PYTHON_VERSION=3.13.5`,
     `ALLOWED_ORIGINS` (your Vercel URL), `COOKIE_SECURE=true`, `REGISTRATION_MODE=first_user`
4. Vercel: import the repo, root directory `apps/web`, set `API_URL` to the Render URL, deploy.
5. Put the final Vercel URL in Render's `ALLOWED_ORIGINS`.
6. Register your account immediately: with `first_user`, whoever registers first owns the server.

A free Render service sleeps when idle, so the first request can take about a minute.
See docs/COST_CONTROL.md, docs/ARCHITECTURE.md and docs/AGENT_INTELLIGENCE.md.
