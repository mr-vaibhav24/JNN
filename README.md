# JNN Platform

A complaint system planned for Jaipur. **It is at an early stage and is not an official website.**

| Folder | What is inside |
| :--- | :--- |
| `apps/web` | Website (Next.js) |
| `apps/api` | Main server (FastAPI) |
| `apps/voice-ai` | Neha voice service (placeholder) |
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

## Git rules
Work on a branch such as `feat/claude-JNN-001-monorepo`. Only Claude may push to `main`. Other agents open pull requests.
