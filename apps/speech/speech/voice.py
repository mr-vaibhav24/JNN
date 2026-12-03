"""Speaking: changes words to Neha's voice, with Kokoro on this computer."""

import json
import re
import threading
from typing import Any

import numpy as np
from numpy.typing import NDArray

from speech.models import folder
from speech.settings import Settings
from speech.wav import RATE, Sound, change_rate

OWN_RATE = 24_000
MOST_SIGNS = 500  # what Kokoro can say in one go
VOICES = {"hf_alpha": "hi", "hf_beta": "hi", "af_heart": "en-us"}  # voice: language
PAUSE = np.zeros(OWN_RATE // 8, dtype=np.float32)


def pieces(words: str) -> list[str]:
    """Sentences, so that a long answer is never cut in the middle."""
    parts = re.split(r"(?<=[।.?!])\s+", re.sub(r"\s+", " ", words).strip())
    return [p for p in parts if p]


class Kokoro:
    def __init__(self, settings: Settings) -> None:
        import onnxruntime
        from misaki.espeak import EspeakG2P

        place = folder(settings, "kokoro")
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = settings.speech_threads
        wanted = ["CUDAExecutionProvider"] if settings.speech_device == "cuda" else []
        self._model = onnxruntime.InferenceSession(
            str(place / "onnx" / "model.onnx"),
            options,
            providers=[*wanted, "CPUExecutionProvider"],
        )
        vocabulary = json.loads((place / "tokenizer.json").read_text("utf-8"))
        self._ids: dict[str, int] = vocabulary["model"]["vocab"]
        self._voices: dict[str, NDArray[np.float32]] = {
            name: np.fromfile(place / "voices" / f"{name}.bin", dtype=np.float32).reshape(
                -1, 1, 256
            )
            for name in VOICES
        }
        self._signs: dict[str, Any] = {
            language: EspeakG2P(language=language) for language in set(VOICES.values())
        }
        self._one_by_one = threading.Lock()  # the pronunciation library is not safe in threads

    def signs(self, words: str, language: str) -> str:
        with self._one_by_one:
            found, _ = self._signs[language](words)
        return str(found)

    def speak(self, words: str, voice: str, speed: float = 1.0) -> Sound:
        out: list[Sound] = []
        for piece in pieces(words):
            ids = [self._ids[c] for c in self.signs(piece, VOICES[voice]) if c in self._ids]
            for at in range(0, len(ids), MOST_SIGNS):
                part = ids[at : at + MOST_SIGNS]
                names = [i.name for i in self._model.get_inputs()]
                values = [
                    np.array([[0, *part, 0]], dtype=np.int64),
                    self._voices[voice][len(part)],
                    np.array([speed], dtype=np.float32),
                ]
                sound = self._model.run(None, dict(zip(names, values, strict=True)))[0]
                out += [np.asarray(sound, dtype=np.float32).reshape(-1), PAUSE]
        if not out:
            return np.zeros(0, dtype=np.float32)
        return change_rate(np.concatenate(out), OWN_RATE, RATE)
