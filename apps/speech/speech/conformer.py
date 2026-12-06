"""Hearing with IndicConformer (AI4Bharat, MIT): Neha's main listener since JNN-053.

It was trained on Indian speech, so it hears Hindi far better than Whisper on our test sounds
(see testsets/README.md). It writes every English word in Hindi letters ("स्ट्रीट लाइट"); words in
the table of speech/mixed.py are written back in English letters, so Neha understands "yes".
Its sound preparation needs PyTorch:
install it with  uv sync --group conformer
"""

import importlib
import json
import math
from typing import Any

import numpy as np

from speech.ears import FULL_SECONDS, Hearing, Language
from speech.mixed import english_words
from speech.models import folder
from speech.places import fix_places
from speech.settings import Settings
from speech.wav import RATE, Sound

LANGUAGE = "hi"  # the Hindi word list; English words come out in Hindi letters
BLANK = 256  # "nothing new here"
START = 256  # the first token given to the decoder
MOST_PER_STEP = 10  # tokens one sound step may add
LAYERS, SIZE = 2, 640  # the decoder's memory
PARTS = ("encoder", "rnnt_decoder", "joint_enc", "joint_pred", "joint_pre_net")


class Conformer:
    def __init__(self, settings: Settings) -> None:
        import onnxruntime as ort
        from faster_whisper.vad import get_speech_timestamps

        torch: Any = importlib.import_module("torch")  # optional: uv sync --group conformer
        assets = folder(settings, "indic-conformer") / "assets"
        options = ort.SessionOptions()
        if settings.speech_threads:
            options.intra_op_num_threads = settings.speech_threads
            torch.set_num_threads(settings.speech_threads)
        cpu = ["CPUExecutionProvider"]
        self._torch = torch
        self._fix_places = settings.speech_fix_places
        self._has_speech = get_speech_timestamps
        self._prepare = torch.jit.load(str(assets / "preprocessor.ts"), map_location="cpu")
        self._part: dict[str, Any] = {
            name: ort.InferenceSession(str(assets / f"{name}.onnx"), options, providers=cpu)
            for name in (*PARTS, f"joint_post_net_{LANGUAGE}")
        }
        self._tokens: list[str] = json.loads((assets / "vocab.json").read_text("utf-8"))[LANGUAGE]
        # The first use is slow. It happens here, so no caller waits for it.
        self._decode(self._encode(np.zeros(RATE, dtype=np.float32)))

    def hear(self, sound: Sound, language: Language) -> str:
        return self.listen(sound, language).text

    def listen(self, sound: Sound, language: Language) -> Hearing:
        sound = sound[: FULL_SECONDS * RATE]
        if len(sound) < RATE // 5 or not self._has_speech(sound):
            return Hearing(no_speech_prob=1.0)
        tokens = self._decode(self._encode(sound))
        words = join(tokens)
        text = " ".join(w for w, _ in words)
        if self._fix_places:
            text = fix_places(text)
        text = english_words(text)  # the writing rule: English words in English letters
        logs = [math.log(max(p, 1e-9)) for _, p in tokens]
        return Hearing(
            text=text,
            avg_logprob=sum(logs) / len(logs) if logs else 0.0,
            words=words,
        )

    def _encode(self, sound: Sound) -> np.ndarray:
        torch = self._torch
        signal = torch.from_numpy(np.ascontiguousarray(sound, dtype=np.float32))[None]
        with torch.inference_mode():
            ready, length = self._prepare(
                input_signal=signal, length=torch.tensor([signal.shape[-1]])
            )
        encoded, _ = self._part["encoder"].run(
            ["outputs", "encoded_lengths"],
            {"audio_signal": ready.numpy(), "length": length.numpy()},
        )
        return np.asarray(encoded, dtype=np.float32)

    def _decode(self, encoded: np.ndarray) -> list[tuple[str, float]]:
        """Greedy RNN-T decoding: each token, and how sure the model was of it (0..1)."""
        steps = self._part["joint_enc"].run(["output"], {"input": encoded.transpose(0, 2, 1)})[0]
        last = START
        memory = (np.zeros((LAYERS, 1, SIZE), np.float32), np.zeros((LAYERS, 1, SIZE), np.float32))
        found: list[tuple[str, float]] = []
        guess, new_memory = self._predict(last, memory)
        for t in range(steps.shape[1]):
            for _ in range(MOST_PER_STEP):
                both = steps[:, t : t + 1, :] + guess
                joined = self._part["joint_pre_net"].run(["output"], {"input": both})[0]
                logits = (
                    self._part[f"joint_post_net_{LANGUAGE}"]
                    .run(["output"], {"input": joined})[0]
                    .reshape(-1)
                )
                chances = np.exp(logits - logits.max())
                chances /= chances.sum()
                token = int(chances.argmax())
                if token == BLANK:
                    break
                found.append((self._tokens[token], float(chances[token])))
                last, memory = token, new_memory
                guess, new_memory = self._predict(last, memory)
        return found

    def _predict(
        self, last: int, memory: tuple[np.ndarray, np.ndarray]
    ) -> tuple[np.ndarray, tuple[np.ndarray, np.ndarray]]:
        out, _, first, second = self._part["rnnt_decoder"].run(
            ["outputs", "prednet_lengths", "states", "162"],
            {
                "targets": np.array([[last]], np.int32),
                "target_length": np.array([1], np.int32),
                "states.1": memory[0],
                "onnx::Slice_3": memory[1],
            },
        )
        guess = self._part["joint_pred"].run(["output"], {"input": out.transpose(0, 2, 1)})[0]
        return guess, (first, second)


def join(tokens: list[tuple[str, float]]) -> list[tuple[str, float]]:
    """Tokens into words. "▁" starts a new word; a word is as sure as its least sure piece."""
    words: list[tuple[str, float]] = []
    for piece, chance in tokens:
        if piece.startswith("▁") or not words:
            words.append((piece.removeprefix("▁"), chance))
        else:
            text, sure = words[-1]
            words[-1] = (text + piece, min(sure, chance))
    return [(w, p) for w, p in words if w]
