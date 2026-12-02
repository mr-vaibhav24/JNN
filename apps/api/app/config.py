from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="JNN_", env_file="../../.env", extra="ignore")

    environment: Literal["development", "test", "production"] = "production"
    allowed_origins: list[str] = []
    app_database_url: SecretStr | None = None
    public_database_url: SecretStr | None = None
    jobs_database_url: SecretStr | None = None
