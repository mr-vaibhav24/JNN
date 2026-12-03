"""Hearing: changes a caller's voice to words, with Whisper on this computer.

Whisper always works on 30 seconds, also when the caller says only "yes". On a computer without a
graphics card that takes about 10 seconds. So only a short piece is given to it (about 2.5 seconds
of work). Very short pieces make Whisper repeat itself: one copy is kept. If that is not possible,
the full 30 seconds are used.
"""

import re
import zlib
from typing import Any, Literal

import numpy as np

from speech.models import folder
from speech.settings import Settings
from speech.wav import RATE, Sound

Language = Literal["en", "hi"]
FULL_SECONDS = 30
REPEATS = 2.4  # text that can be made this much smaller says the same thing again and again
# Words that callers often use. They help Whisper to spell names and numbers.
HINTS: dict[Language, str] = {
    "hi": (
        "जयपुर नगर निगम की शिकायत। वार्ड बहत्तर। मानसरोवर, मालवीय नगर, जौहरी बाज़ार, वैशाली नगर,"
        " सांगानेर। स्ट्रीट लाइट, कचरा, नाली, सीवर, सड़क, गड्ढा, पानी। हाँ, नहीं।"
    ),
    "en": (
        "A complaint for Jaipur. Ward seventy-two. Mansarovar, Malviya Nagar, Johari Bazar,"
        " Vaishali Nagar, Sanganer. Street light, garbage, drain, sewer, road, pothole, water."
    ),
}
# Whisper was trained on videos. On noise it invents these.
INVENTED = ("subscribe", "सब्सक्राइब", "thank you for watching", "thanks for watching", "subtitles")


class Whisper:
    def __init__(self, settings: Settings) -> None:
        from faster_whisper import WhisperModel
        from faster_whisper.tokenizer import Tokenizer
        from faster_whisper.vad import get_speech_timestamps

        self._least = settings.speech_least_seconds
        self._has_speech = get_speech_timestamps
        self._model = WhisperModel(
            str(folder(settings, settings.speech_ears)),
            device=settings.speech_device,
            compute_type="int8" if settings.speech_device == "cpu" else "float16",
            cpu_threads=settings.speech_threads,
            num_workers=settings.speech_at_once,
            local_files_only=True,
        )
        self._words = {
            language: Tokenizer(
                self._model.hf_tokenizer, True, task="transcribe", language=language
            )
            for language in HINTS
        }
        # The first use is slow. It happens here, so no caller waits for it.
        self._try(np.zeros(RATE, dtype=np.float32), "hi", self._least * RATE)

    def hear(self, sound: Sound, language: Language) -> str:
        sound = sound[: FULL_SECONDS * RATE]
        if len(sound) < RATE // 5 or not self._has_speech(sound):
            return ""
        size = max(self._least * RATE, len(sound) + RATE * 3 // 2)
        words, again = self._try(sound, language, size)
        if again and size < FULL_SECONDS * RATE:
            words, _ = self._try(sound, language, FULL_SECONDS * RATE)
        return words

    def _try(self, sound: Sound, language: Language, size: int) -> tuple[str, bool]:
        """The words, and whether they look wrong."""
        from faster_whisper.transcribe import get_ctranslate2_storage

        size = min(size, FULL_SECONDS * RATE)
        padded = np.concatenate([sound, np.zeros(size - len(sound), dtype=np.float32)])
        found = self._model.feature_extractor(padded)[None]
        found = found[:, :, : found.shape[2] // 2 * 2]
        encoded = self._model.model.encode(get_ctranslate2_storage(found), to_cpu=False)
        coder: Any = self._words[language]
        prompt = [coder.sot_prev, *coder.encode(" " + HINTS[language])]
        prompt += [*coder.sot_sequence, coder.no_timestamps]
        most = 30 + 15 * len(sound) // RATE  # nobody speaks faster
        result = self._model.model.generate(
            encoded,
            [prompt],
            beam_size=1,
            sampling_temperature=0.0,
            max_length=len(prompt) + most,
            return_scores=True,
            return_no_speech_prob=True,
        )[0]
        ids = result.sequences_ids[0]
        said = str(coder.decode(ids)).strip()
        words = once(said)
        if result.no_speech_prob > 0.6 and result.scores[0] < -0.8:
            return "", False
        return clean(words), words == said and (len(ids) >= most or repeats(words))


def once(words: str) -> str:
    """ "Ward two. Ward two. Ward" is "Ward two." Digits are left alone: they may be a number."""
    parts = [p for p in re.split(r"(?<=[.?!।])\s+", words) if p]
    first = parts[0] if parts else ""
    if len(parts) < 2 or re.fullmatch(r"[\d.,\s]*", first):
        return words
    same = all(p == first for p in parts[1:-1]) and first.startswith(parts[-1].rstrip(".?!।"))
    return first if same else words


def repeats(words: str) -> bool:
    data = words.encode()
    return len(data) > 60 and len(data) / len(zlib.compress(data)) > REPEATS


def clean(words: str) -> str:
    return "" if any(x in words.lower() for x in INVENTED) else words
