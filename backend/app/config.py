from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    app_base_url: str = "http://localhost:8000"
    paymob_api_base_url: str = "https://accept.paymob.com"
    paymob_api_secret: str = ""
    paymob_public_key: str = ""
    paymob_currency: str = "EGP"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
