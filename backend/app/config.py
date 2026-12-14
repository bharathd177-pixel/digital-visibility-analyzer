"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root: digital-visibility-analyzer/
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Runtime settings for local and future server deployments."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = f"sqlite:///{(PROJECT_ROOT / 'data' / 'dva.db').as_posix()}"
    reports_dir: str = str(PROJECT_ROOT / "backend" / "reports")
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    ai_api_key: str = ""
    ai_enabled: bool = False
    request_timeout: int = 20
    user_agent: str = (
        "DigitalVisibilityAnalyzer/1.0 (+local; SEO-AEO-GEO audit tool)"
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def reports_path(self) -> Path:
        path = Path(self.reports_dir)
        if not path.is_absolute():
            path = PROJECT_ROOT / path
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def sqlalchemy_database_url(self) -> str:
        url = self.database_url
        if url.startswith("sqlite:///./"):
            relative = url.replace("sqlite:///./", "", 1)
            abs_path = (PROJECT_ROOT / relative).resolve()
            abs_path.parent.mkdir(parents=True, exist_ok=True)
            return f"sqlite:///{abs_path.as_posix()}"
        return url

    @property
    def has_ai_integration(self) -> bool:
        return bool(self.ai_enabled and self.ai_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
