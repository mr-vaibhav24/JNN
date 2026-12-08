"""Indic Parler-TTS (AI4Bharat, Apache 2.0) on this computer. Needs: uv sync --group model

Download once (about 3.8 GB): python -m voice.parler
The owner must first accept the model's terms on Hugging Face; HF_TOKEN in .env.
No words are sent anywhere: the model runs here.
"""

import os
import threading
from pathlib import Path
from typing import Any

import numpy as np

from voice.settings import Settings
from voice.sound import RATE, Sound, change_rate, pieces, readable
from voice.tone import describe

REPO = "ai4bharat/indic-parler-tts"
VERSION = "660bc53c64ae83150613264111708a0465211237"
# The description is read with this tokenizer (the model's own text encoder).
DESCRIPTION_REPO = "google/flan-t5-large"
DESCRIPTION_VERSION = "0613663d0d48ea86ba8cb3d7a44f0f65dc596a2a"
FILES = ("*.json", "*.model", "*.safetensors", "README.md")
PAUSE = np.zeros(RATE // 6, dtype=np.float32)


def folder(settings: Settings) -> Path:
    return Path(settings.speech_models) / "indic-parler-tts"


def precision(torch: Any, settings: Settings) -> Any:
    if settings.voice_device == "cpu" or settings.voice_precision == "float32":
        return torch.float32
    if settings.voice_precision == "auto":
        return torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    return getattr(torch, settings.voice_precision)


class Parler:
    def __init__(self, settings: Settings) -> None:
        import torch

        from voice.compat import fill_in, link_shared

        fill_in()
        from parler_tts import ParlerTTSForConditionalGeneration
        from transformers import AutoTokenizer

        if settings.voice_threads:
            torch.set_num_threads(settings.voice_threads)
        place = folder(settings)
        self._torch = torch
        self._device = settings.voice_device
        size = precision(torch, settings)
        model = ParlerTTSForConditionalGeneration.from_pretrained(place, dtype=size)
        link_shared(model)
        self._model: Any = model.to(self._device).eval()
        self._words: Any = AutoTokenizer.from_pretrained(place)
        self._describer: Any = AutoTokenizer.from_pretrained(place / "description")
        self._rate = int(self._model.config.sampling_rate)
        self._speakers = {"hi": settings.voice_hindi, "en": settings.voice_english}
        self._one_by_one = threading.Lock()
        if self._device == "cuda":
            # The card prepares its programs on the first sentence; the first caller must not wait.
            self.speak("नमस्ते।", "hi")

    def speak(self, words: str, language: str) -> Sound:
        out: list[Sound] = []
        for sentence in pieces(words):
            told = self._describer(
                describe(sentence, self._speakers[language]), return_tensors="pt"
            ).to(self._device)
            said = self._words(readable(sentence, language), return_tensors="pt").to(self._device)
            with self._one_by_one, self._torch.inference_mode():
                made = self._model.generate(
                    input_ids=told.input_ids,
                    attention_mask=told.attention_mask,
                    prompt_input_ids=said.input_ids,
                    prompt_attention_mask=said.attention_mask,
                    num_return_sequences=1,  # new transformers leaves it empty
                )
            sound = np.asarray(made.float().cpu().numpy(), dtype=np.float32).reshape(-1)
            out += [change_rate(sound, self._rate, RATE), PAUSE]
        return np.concatenate(out) if out else np.zeros(0, dtype=np.float32)


def download(settings: Settings) -> None:
    from huggingface_hub import snapshot_download

    token = os.environ.get("HF_TOKEN") or None
    place = folder(settings)
    snapshot_download(
        REPO, revision=VERSION, local_dir=place, allow_patterns=list(FILES), token=token
    )
    snapshot_download(
        DESCRIPTION_REPO,
        revision=DESCRIPTION_VERSION,
        local_dir=place / "description",
        allow_patterns=["tokenizer*.json", "special_tokens_map.json", "spiece.model"],
    )
    print("Neha's voice is ready in", place)


if __name__ == "__main__":
    download(Settings())
