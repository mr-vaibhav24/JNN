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

The rule for writing mixed sentences (Hindi words in Hindi letters, English words in English letters) comes from `JNN-053`.
