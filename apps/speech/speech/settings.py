from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# IndicConformer needs PyTorch: uv sync --group conformer
EarsName = Literal["whisper-turbo", "whisper-small", "indic-conformer"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="JNN_", env_file="../../.env", extra="ignore")

    speech_key: SecretStr | None = None  # shared with Neha's service
    speech_models: str = "../../models"
    speech_ears: EarsName = "whisper-turbo"
    # A second hearing model on trial (JNN-056): Neha compares it, and lets it hear a few calls.
    speech_trial: EarsName | None = None
    speech_device: Literal["cpu", "cuda"] = "cpu"
    # Nearly-right Jaipur place names are written as on the list (JNN-053). Off only to measure.
    speech_fix_places: bool = True
    # More is safer and slower: 30 with a graphics card, 10 without.
    speech_least_seconds: int = Field(default=10, ge=5, le=30)
    speech_threads: int = Field(default=0, ge=0, le=128)  # 0: the program decides
    speech_at_once: int = Field(default=1, ge=1, le=32)  # how many pieces are worked on together
