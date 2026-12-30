# Architecture

    Browser -> Next.js (Vercel) --/api/v1 proxy--> FastAPI (Render) -> PostgreSQL (Neon)
                                                        |-> model providers (OpenAI-compatible)

- **Same-origin proxy:** the session cookie stays first-party; no CORS access is granted.
- **Sessions:** random token in an HttpOnly cookie, only its SHA-256 stored. Passwords use Argon2.
- **CSRF:** writes need a custom header and, if sent, an allowed Origin.
- **Isolation:** every agent, conversation and log query is scoped to the signed-in user (tested).
- **Secrets:** provider keys live only in server environment variables.
- **Rate limits:** in memory, so correct for a single API instance; move to the database before scaling out.
- **Chat:** request/response, no streaming yet. A failed model call saves no messages.

## Database
users, sessions, agents, conversations, messages, activity_logs. Other tables arrive with their modules.

## API (/api/v1)
auth/{status,register,login,logout,me}; agents (CRUD), agents/{id}/{duplicate,execute,conversations};
conversations/{id}/messages; providers, providers/{id}/models; activity; dashboard; health.
Interactive reference: `/docs` on the API server.

## Roadmap
1. ATLAS delegation with LangGraph (bounded depth, timeouts, retries), tasks table
2. MCP Hub (Streamable HTTP), tool permissions and approval gates together
3. Memory and Knowledge Hub (pgvector)
4. Workflows (needs a scheduler that survives free-tier sleep)
