"""Old voice against new voice, to listen to and to time. Only Neha's own sentences.

    python -m voice.compare [speech server address]

Writes models/listen/old-1.wav, new-1.wav and so on, and prints how long each sentence took.
"""

import json
import sys
import time
import urllib.request
from pathlib import Path

from voice import sound
from voice.settings import Settings

SENTENCES = [
    "नमस्ते जी! मैं नेहा बोल रही हूँ, कंप्यूटर सहायक। बताइए, क्या परेशानी है?",
    "ओह, यह तो परेशानी वाली बात है। यह किस वार्ड में है?",
    "अच्छा, समझ गई। पूरा पता बता दीजिए, जैसे मकान नंबर, गली, और पास में कोई पहचान की जगह।",
    "धन्यवाद, रमेश जी। अपना दस अंकों का मोबाइल नंबर बताइए, आराम से।",
    "माफ़ कीजिए, मैं ठीक से समझ नहीं पाई। एक बार फिर बताइए?",
    "बढ़िया, आपकी शिकायत दर्ज हो गई है। शिकायत नंबर है J N N 0 0 1 2 1 3 0। धन्यवाद, आपका दिन अच्छा रहे।",
]


def old_voice(url: str, key: str, words: str) -> bytes:
    request = urllib.request.Request(  # noqa: S310 - our own speech server on this computer
        f"{url}/v1/audio/speech",
        data=json.dumps({"input": words, "voice": "hf_alpha"}).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=120) as answer:  # noqa: S310
        return bytes(answer.read())


def main() -> None:
    from voice.parler import Parler

    settings = Settings()
    key = settings.speech_key.get_secret_value() if settings.speech_key else ""
    url = sys.argv[1] if len(sys.argv) > 1 else ""
    out = Path(settings.speech_models) / "listen"
    out.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    voice = Parler(settings)
    print(f"model loaded in {time.perf_counter() - start:.0f} s")
    for n, words in enumerate(SENTENCES, 1):
        if url:
            (out / f"old-{n}.wav").write_bytes(old_voice(url, key, words))
        start = time.perf_counter()
        made = voice.speak(words, "hi")
        took = time.perf_counter() - start
        (out / f"new-{n}.wav").write_bytes(sound.write(made))
        print(f"{n}: {len(made) / sound.RATE:.1f} s of speech made in {took:.1f} s")
    print("files in", out.resolve())


if __name__ == "__main__":
    main()
