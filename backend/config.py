from datetime import timedelta, timezone
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

IST = timezone(timedelta(hours=5, minutes=30))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).parent / ".env",
        extra="ignore",
    )

    database_url: str
    jwt_secret: str

    frontend_url: str = "http://localhost:5173"


settings = Settings()
