from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/agentverse"
    # first_user: only the first account can register (safe default, your model keys are shared)
    registration_mode: str = "first_user"  # first_user | open | closed
    allowed_origins: str = "http://localhost:3000"
    cookie_secure: bool = True
    session_ttl_hours: int = 168
    chat_rate_per_minute: int = 20

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"
    groq_api_key: str = ""
    groq_model: str = ""
    openrouter_api_key: str = ""
    openrouter_model: str = ""
    ollama_base_url: str = ""
    ollama_model: str = ""
    custom_base_url: str = ""
    custom_api_key: str = ""
    custom_model: str = ""

    @property
    def origins(self) -> set[str]:
        return {o.strip().rstrip("/") for o in self.allowed_origins.split(",") if o.strip()}

    @property
    def sqlalchemy_url(self) -> str:
        # Hosting dashboards hand out postgres:// URLs; select the psycopg 3 driver.
        url = self.database_url
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix):]
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()
