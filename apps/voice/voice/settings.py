from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="JNN_", env_file="../../.env", extra="ignore")

    speech_key: SecretStr | None = None  # the same shared key as the speech server
    speech_models: str = "../../models"
    voice_device: Literal["cpu", "cuda"] = "cpu"
    voice_threads: int = Field(default=0, ge=0, le=128)  # 0: the program decides
    # The model's own speakers (see its model card). Divya is warm and clear in Hindi.
    voice_hindi: str = "Divya"
    voice_english: str = "Mary"
