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

    sms_gateway_url: str = ""
    sms_gateway_user: str = ""
    sms_gateway_password: str = ""
    sms_webhook_key: str = ""
    sms_only_to: str = ""


settings = Settings()
