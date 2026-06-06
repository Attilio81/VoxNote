from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    TELEGRAM_BOT_TOKEN: SecretStr
    AUTHORIZED_USER_ID: int

    OPENAI_API_KEY: SecretStr
    DEEPSEEK_API_KEY: SecretStr


@lru_cache
def get_settings() -> Settings:
    return Settings()
