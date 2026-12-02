# JNN Platform

A complaint system planned for Jaipur. **It is at an early stage and is not an official website.**

| Folder | What is inside |
| :--- | :--- |
| `apps/web` | Website (Next.js) |
| `apps/api` | Main server (FastAPI) |
| `apps/voice-ai` | Neha voice service (port 8001; typed calls for now) |
| `database` | Database design and tests |
| `docs` | Project documents: start with `MEMORY.md` and `ROADMAP.md` |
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

## Server (same checks for apps/voice-ai)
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
    uv run uvicorn app.main:app                                  # server
    uv run python -m procrastinate --app=app.jobs.app worker     # reminders, in a second window
    uv run --env-file ../../.env python -m app.dev_messages      # shows waiting alerts and links

## Backups
Run these from `apps/api`. The backup folder must be on another computer or disk.

    uv run --env-file ../../.env python -m app.backup keygen KEYFILE   # once; put the printed line in .env
    uv run --env-file ../../.env python -m app.backup run              # every hour or day, on a timer
    uv run --env-file ../../.env python -m app.backup status           # fails if the newest is too old
    uv run --env-file ../../.env python -m app.backup restore newest KEYFILE   # empty database only

After a restore, stop the old timers, then run the migrations and `app.set_passwords` again. Keep `KEYFILE` and a copy of `.env` somewhere safe, away from the server. Without them the backups or phone numbers cannot be read. Work done after the last backup is lost, so run it often.

## Git rules
Work on a branch such as `feat/claude-JNN-001-monorepo`. Only Claude may push to `main`. Other agents open pull requests.
