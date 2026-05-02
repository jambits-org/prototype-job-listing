from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parents[1] / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # OpenAI
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    # Database (Supabase Postgres)
    db_host: str = "localhost"
    db_port: int = 6543
    db_name: str = "postgres"
    db_user: str = "postgres"
    db_password: str = ""

    # App
    session_secret: str = "jambits-session-secret-change-me"
    session_max_age: int = 86400 * 7  # 7 days

    # Branding
    app_name: str = "Jambits.io"
    contact_email: str = "connect@jambits.io"

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
            f"?sslmode=require"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
