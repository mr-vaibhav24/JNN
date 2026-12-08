from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="JNN_", env_file="../../.env", extra="ignore")

    speech_key: SecretStr | None = None  # the same shared key as the speech server
    speech_models: str = "../../models"
    voice_device: Literal["cpu", "cuda"] = "cpu"
    voice_threads: int = Field(default=0, ge=0, le=128)  # 0: the program decides
    # Number size on a graphics card: "auto" picks bfloat16 where the card has it (L4, A10 and
    # newer), else float16 (T4). Half-size numbers are about twice as fast and sound the same.
    # The CPU always uses float32.
    voice_precision: Literal["auto", "float32", "float16", "bfloat16"] = "auto"
    # The model's own speakers (see its model card). Divya is warm and clear in Hindi.
    voice_hindi: str = "Divya"
    voice_english: str = "Mary"
