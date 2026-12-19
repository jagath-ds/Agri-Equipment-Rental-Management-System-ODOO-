"""
What:  Reads our settings (database address, frontend address) from the .env file.
Why:   Passwords must not be written in code, because code goes to GitHub.
       It also lets each teammate use their own database without editing code.
Used by: database.py and main.py (later also the login and SMS code).
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # The full path is used so .env is found no matter which folder we run from.
    # extra="ignore": an unknown line in someone's .env should not stop the app.
    model_config = SettingsConfigDict(
        env_file=Path(__file__).parent / ".env",
        extra="ignore",
    )

    # No default on purpose: if it is missing, the app stops at once with a clear
    # error instead of quietly connecting to the wrong database.
    database_url: str

    # 5173 is the port Vite (the React dev server) uses by default.
    frontend_url: str = "http://localhost:5173"


settings = Settings()
