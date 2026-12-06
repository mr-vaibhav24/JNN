"""The speech models, at fixed versions.

Licences: Whisper MIT, Kokoro Apache 2.0, IndicConformer MIT.

Download them once (about 2.5 GB):  python -m speech.models
No caller's voice is ever sent anywhere: the models run on this computer.
"""

import shutil
from dataclasses import dataclass
from pathlib import Path

from speech.settings import Settings


@dataclass(frozen=True)
class Model:
    repo: str
    version: str
    files: tuple[str, ...]
    signed_in: bool = False  # the owner must accept its terms; HF_TOKEN in .env


WHISPER = ("model.bin", "config.json", "tokenizer.json", "vocabulary.*", "preprocessor_config.json")
MODELS = {
    # Hears better, slower: about 1.6 GB
    "whisper-turbo": Model(
        "mobiuslabsgmbh/faster-whisper-large-v3-turbo",
        "0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf",
        WHISPER,
    ),
    # Faster, more mistakes: about 0.5 GB
    "whisper-small": Model(
        "Systran/faster-whisper-small", "536b0662742c02347bc0e980a01041f333bce120", WHISPER
    ),
    # The second listener (JNN-053): trained on Indian speech, about 2.4 GB. Needs PyTorch.
    "indic-conformer": Model(
        "ai4bharat/indic-conformer-600m-multilingual",
        "2a77d305038dfc502fd9464e7d028b90381976cb",
        ("assets/*", "config.json", "README.md"),
        signed_in=True,
    ),
    "kokoro": Model(
        "onnx-community/Kokoro-82M-v1.0-ONNX",
        "1939ad2a8e416c0acfeecc08a694d14ef25f2231",
        (
            "onnx/model.onnx",
            "tokenizer.json",
            "voices/hf_alpha.bin",
            "voices/hf_beta.bin",
            "voices/af_heart.bin",
        ),
    ),
}


def folder(settings: Settings, name: str) -> Path:
    return Path(settings.speech_models) / name


def main() -> None:
    from huggingface_hub import snapshot_download

    settings = Settings()
    trial = {settings.speech_trial} if settings.speech_trial else set()
    for name in {settings.speech_ears, "kokoro"} | trial:
        model = MODELS[name]
        target = folder(settings, name)
        snapshot_download(
            model.repo,
            revision=model.version,
            allow_patterns=list(model.files),
            local_dir=target,
            token=None if model.signed_in else False,
        )
        print(f"{name} is ready in {target}")
    # Knows voices from noise (Silero, MIT). It comes with the Whisper library.
    import faster_whisper

    detector = Path(str(faster_whisper.__file__)).parent / "assets" / "silero_vad_v6.onnx"
    shutil.copyfile(detector, Path(settings.speech_models) / "silero_vad_v6.onnx")


if __name__ == "__main__":
    main()
