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

### The second listener: IndicConformer (`JNN-053`, 6 December 2026)

`indic-conformer` (AI4Bharat, MIT, 600M, run on this computer without a graphics card) passed the gate against `whisper-turbo`. Both with the place fix:

| Set | Words wrong: turbo → IndicConformer | Places and numbers wrong: turbo → IndicConformer |
|---|---|---|
| Clear Hindi | 30.2% → 2.9% | 30.3% → 27.3% |
| Telephone | 35.9% → 17.3% | 40.8% → 34.7% |
| Mixed | 36.7% → 12.0% (13.9% before the near-match of English words, JNN-057) | 4.2% → 0.0% |
| Places | 35.3% → 10.3% | 16.0% → 16.0% |

Things to know:

- It writes English words in Hindi letters. The speech server writes the words of the table in `speech/mixed.py` back in English letters (`स्ट्रीट लाइट` → `street light`, `यस` → `yes`, `सेवेंटी टू` → `seventy two`), so Neha understands them. Number and yes/no words were added to the table on 6 December; this also counts them right in the gate.
- Spoken numbers stay words (`नौ आठ सात`). Telephone sound is still hard for both listeners.
- Hearing all 100 test sounds took about a minute on this computer. One answer takes about half a second (Whisper turbo: about 3 seconds).
- **Since 6 December 2026 it is Neha's main listener** (`JNN_SPEECH_EARS=indic-conformer`), with Whisper turbo as the second (`JNN_SPEECH_TRIAL=whisper-turbo`). A full test phone call: Neha starts answering after 0.8 seconds in the middle.
- It needs PyTorch (`uv sync --group conformer`), and the owner's Hugging Face sign-in to download (`HF_TOKEN` in `.env`, then `JNN_SPEECH_TRIAL=indic-conformer python -m speech.models`).
- A joined place name (`वैशालीनगर`) is now written as on the list (`वैशाली नगर`). Turbo's results did not change with this.
