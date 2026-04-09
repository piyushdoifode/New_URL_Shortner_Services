from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_ignore_empty=True,
        extra="ignore",
    )

    PROJECT_NAME: str = "URL Shortener Service"

    # ── Database ──────────────────────────────────────────────────────────
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "url_shortener"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def DATABASE_URL_SYNC(self) -> str:
        """Used by Alembic migrations (synchronous driver)."""
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # ── Service ───────────────────────────────────────────────────────────
    # Base URL prepended to short codes in responses (FR-01)
    BASE_URL: str = "http://localhost:8000"

    # Short-code generation (FR-01, NFR-08)
    SHORT_CODE_LENGTH: int = 8
    SHORT_CODE_MAX_RETRIES: int = 10

    # ── Rate limiting (NFR-03) ────────────────────────────────────────────
    RATE_LIMIT_CREATE_PER_MINUTE: int = 100
    RATE_LIMIT_REDIRECT_PER_MINUTE: int = 1000

    # ── Safety checker (FR-10, NFR-05) ───────────────────────────────────
    SAFETY_CHECK_ENABLED: bool = True
    SAFETY_CHECK_URL: str = ""          # external safe-browsing endpoint
    SAFETY_FAIL_OPEN: bool = False      # False = reject on timeout/error
    SAFETY_CHECK_TIMEOUT: float = 2.0


settings = Settings()
