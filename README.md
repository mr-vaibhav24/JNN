# JNN Platform

A complaint system planned for Jaipur. **It is at an early stage and is not an official website.**

| Folder | What is inside |
| :--- | :--- |
| `apps/web` | Website (Next.js) |
| `apps/api` | Main server (FastAPI) |
| `apps/voice-ai` | Neha voice service (port 8001) |
| `apps/speech` | Neha's hearing and speaking (port 8002; optional) |
| `database` | Database design and tests |
| `docs` | Project documents: start with `MEMORY.md` and `ROADMAP.md`. The owner starts with `OWNER.md` |
| `archive` | First version of the documents |

## You need
Node 22+, pnpm, Python 3.12+ and [uv](https://docs.astral.sh/uv/).

## Website and database
    pnpm install
    pnpm dev        # http://localhost:3000
    pnpm lint
    pnpm typecheck
    pnpm test
    pnpm build
    pnpm test:db    # no Docker needed

## Server (same checks for apps/voice-ai and apps/speech)
    cd apps/api
    uv sync
    uv run uvicorn app.main:app --reload    # http://localhost:8000/health
    uv run ruff check .
    uv run mypy .
    uv run pytest

## Everything together (needs Docker)
    node scripts/make-env.mjs        # makes .env with random passwords
    docker compose --env-file .env -f infra/docker-compose.yml up -d --wait
    cd apps/api
    uv run --env-file ../../.env alembic upgrade head
    uv run --env-file ../../.env python -m app.set_passwords
    uv run --env-file ../../.env python -m app.seed_jaipur       # test data only
    uv run --env-file ../../.env python -m app.seed_demo         # made-up complaints for a demo (docs/DEMO.md)
    uv run uvicorn app.main:app                                  # server
    uv run python -m procrastinate --app=app.jobs.app worker     # reminders, in a second window
    uv run --env-file ../../.env python -m app.dev_messages      # shows waiting alerts and links

## Neha's voice on this PC (optional)
Without this, callers type to Neha. The models need 2 GB of disk and 3 GB of memory.

    cd apps/speech
    uv sync
    uv run python -m speech.models       # once: downloads the models
    uv run uvicorn --factory speech.main:create_app --host 127.0.0.1 --port 8002

Then set `JNN_SPEECH_URL` and `JNN_VAD_MODEL` in `.env` (see `.env.example`) and start Neha in a second window:

    cd apps/voice-ai
    uv run uvicorn agent.main:app --host 127.0.0.1 --port 8001

`uv run python -m speech.measure -v` counts wrongly heard words.

A more natural voice (optional, JNN-068): AI4Bharat's Indic Parler-TTS in `apps/voice`. Accept its
terms on Hugging Face first. It is slow without a graphics card; on a server with an NVIDIA card use
`uv sync --group gpu` and `JNN_VOICE_DEVICE=cuda` (the live server: `docs/LIVE.md`, step 9).

    cd apps/voice
    uv sync --group model
    uv run python -m voice.parler        # once: downloads the model (about 3.8 GB)
    uv run uvicorn --factory voice.main:create_app --host 127.0.0.1 --port 8003

Then set `JNN_VOICE_URL=http://127.0.0.1:8003` in `.env` and start Neha again.

## Backups
Run these from `apps/api`. The backup folder must be on another computer or disk.

    uv run --env-file ../../.env python -m app.backup keygen KEYFILE   # once; put the printed line in .env
    uv run --env-file ../../.env python -m app.backup run              # every hour or day, on a timer
    uv run --env-file ../../.env python -m app.backup status           # fails if the newest is too old
    uv run --env-file ../../.env python -m app.backup restore newest KEYFILE   # empty database only

After a restore, stop the old timers, then run the migrations and `app.set_passwords` again. Keep `KEYFILE` and a copy of `.env` somewhere safe, away from the server. Without them the backups or phone numbers cannot be read. Work done after the last backup is lost, so run it often.

## Git rules
Work on a branch such as `feat/claude-JNN-001-monorepo`. Only Claude may push to `main`. Other agents open pull requests.
