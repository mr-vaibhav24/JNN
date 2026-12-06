# Fixed test sounds (JNN-056)

Four test sets for `python -m speech.gate`. **Never use them for training**, or the gate means nothing.

| File | What it checks |
|---|---|
| `clean_hindi.jsonl` | clear Hindi |
| `telephone.jsonl` | the same kind of sentences through a telephone line (8 kHz and hiss) |
| `mixed.jsonl` | much Hindi and English mixing |
| `places.jsonl` | Jaipur place names |

One line is one sentence:

```json
{"text": "वार्ड नंबर बहत्तर", "say": "वार्ड नंबर बहत्तर", "phone": false,
 "entities": [{"kind": "ward", "forms": ["72", "बहत्तर"]}]}
```

- `text`: what is really said. `say`: what Kokoro speaks (made on this computer at each run, so no sound file is kept).
- `voice` (`hf_alpha` or `af_heart`) and `language` (`hi` or `en`) are optional.
- `entities`: words that must be heard right. `kind` is `ward`, `mobile`, `place` (these count three times) or `other`. Any of the `forms` counts.
- `audio` instead of `say`: a WAV file in this folder. Only computer-made sound or sound from a person who agreed in writing. **Never a real caller's voice in Git.**

The rule for writing mixed sentences (`JNN-053`): **Hindi words in Hindi letters, English words in English letters**, as in `मेरे घर के पास street light तीन दिन से off है`. All `text` lines follow it. Whisper often writes an English word in Hindi letters (`स्ट्रीट लाइट`); the gate counts that as the same word, with the table of complaint words in `speech/mixed.py`. A word that is missing there counts as wrong: add it to the table, not to one test line.

Place names that Whisper nearly heard right (`मालवी नगर`) are written as on the list in `speech/jaipur_places.txt` by `speech/places.py`, inside the speech server, so the gate measures it. `JNN_SPEECH_FIX_PLACES=false` turns it off to compare. The list was written knowing the test places (they are well-known places of Jaipur), so the place set measures what the fix can do, not how well the list covers the city. The official colony list (`JNN-041`) will replace it.

## Results

`python -m speech.gate run <model> testsets/results/<model>.json` writes one file per hearing model into `results/`. The developer page `/dev/voice-test` shows them side by side, next to a place to hear Neha's voice and to test her hearing with your own voice. Only scores are kept there, never sound or text.
