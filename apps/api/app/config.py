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
    auth_database_url: SecretStr | None = None
    # Each key is 64 hex letters (32 bytes), made by scripts/make-env.mjs
    pii_key: SecretStr | None = None
    hash_key: SecretStr | None = None
    jwt_key: SecretStr | None = None
    link_key: SecretStr | None = None
    site_url: str = "http://localhost:3000"
    s3_endpoint: str | None = None
    s3_access_key: SecretStr | None = None
    s3_secret_key: SecretStr | None = None
    s3_bucket: str = "jnn-private"
    neha_key: SecretStr | None = None  # shared with the voice service
    neha_minute_cost: float | None = None  # rupees; the owner sets it for the chosen server
    # SMS and WhatsApp (JNN-024). Empty means off.
    sms_url: str | None = None
    sms_key: SecretStr | None = None
    sms_header: str | None = None
    sms_templates: str | None = None  # JSON: {"REMINDER_1": "registered number", ...}
    whatsapp_phone_id: str | None = None
    whatsapp_key: SecretStr | None = None
    # Reminder calls (JNN-033). Empty means off.
    phone_url: str | None = None
    phone_key: SecretStr | None = None
    phone_number: str | None = None
