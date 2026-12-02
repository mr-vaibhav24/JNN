# Multi-Agent Orchestration Protocol (`Claude` ↔ `Google Antigravity`)

> **Goal:** Enable seamless, parallel, high-velocity software development between **Agent Claude** and **Agent Google Antigravity** with zero merge conflicts, strict QC, and minimal token cost via **OmniRoute**.

---

## 1. Agent Role Division (Clear Ownership Boundaries)

| Dimension | Agent A: **Claude (Claude Code)** | Agent B: **Google Antigravity** |
| :--- | :--- | :--- |
| **Title** | Tech Lead, Art Director, UI/UX Engineer, QA/QC & Release Manager | Principal Backend Engineer, Logic Builder & AI/Voice Architect |
| **Owned Directories** | `apps/web/**`, `docs/DESIGN.md`, `docs/ROADMAP.md`, `.claude/**` | `apps/api/**`, `apps/voice-ai/**`, `infra/docker*`, `migrations/**` |
| **Core Responsibilities** | Finalize requirements & specs; design Shopify Polaris UI/UX; build Next.js frontend & `/dev` portal; assign backend tickets; review PRs + CodeRabbit feedback; **the only agent allowed to push or merge to `main`**. | Reason through complex backend logic; build FastAPI endpoints, PostGIS queries, PostgreSQL RLS, Procrastinate SLA automation, WhatsApp/SMS adapters, and Phase 2 "Neha" Voice AI pipeline. |
| **Git Permissions** | Push to `feat/claude-*`; **Push directly to `main`** after checks; merge other agents' PRs after QC | Push to `feat/ag-*`; Open PRs; **NEVER push/merge to `main`** |
| **Primary Skills/Tools** | `ui-ux-pro-max`, `taste-skill`, `emil-design-eng`, `impeccable-skill`, `superpowers`, `ralph-loop`, Playwright MCP, CodeRabbit | `graphify`, PostgreSQL MCP, Context7 MCP, Docker MCP, Pytest, Semgrep Security MCP |

---

## 2. Ticket Handoff & QC Lifecycle

```mermaid
sequenceDiagram
    participant Human as Project Owner (/goal)
    participant Claude as Agent Claude (Lead & QC)
    participant Bridge as ROADMAP.md + AGENT_BRIDGE.md
    participant AG as Google Antigravity (Backend & AI)
    participant CR as CodeRabbit + GitHub CI

    Human->>Claude: Initiate /goal for Phase X
    Claude->>Bridge: Assigns Backend Ticket (e.g., JNN-011) with API Contract
    AG->>Bridge: Picks up JNN-011 -> Marks IN_PROGRESS
    AG->>AG: Builds FastAPI + PostGIS + Pytest on feat/ag-JNN-011
    AG->>CR: Opens PR to main & marks JNN-011 READY_FOR_QC
    CR->>Claude: Automated OWASP + Logic Review Posted
    Claude->>Claude: Inspects Diff, Runs RLS & Contract Verification
    alt QC Passes
        Claude->>Bridge: Merges PR to main -> Marks JNN-011 DONE -> Updates MEMORY.md
        Claude->>Claude: Connects Frontend UI to live API
    else Issues Found
        Claude->>Bridge: Marks CHANGES_REQUESTED with exact line feedback
        AG->>AG: Fixes & pushes update -> READY_FOR_QC
    end
```

---

## 3. Contract-First API Handoff Template

Before Antigravity starts a backend ticket—or when updating an existing contract—both agents maintain shared schema alignment using this lightweight handoff block inside PR descriptions or `docs/MEMORY.md`:

```yaml
ticket_id: JNN-011
owner: antigravity
reviewer: claude
endpoint: POST /api/v1/public/complaints
auth: guest_public (rate-limited + captcha)
request_fields:
  - idempotency_key: uuid (required; same key on retry)
  - notice_version: string (required)
  - citizen_name: string (required)
  - mobile: string (10-digit IN)
  - ward_no: int (current ward number, optional if lat/lng or locality provided)
  - locality: string
  - address: string
  - category: string
  - sub_category_1: string
  - sub_category_2: string (optional)
  - photos: file[] (max 3)
  - directory_consent: boolean
response_201:
  - ticket_code: "JNN-0012130"
  - ward_no: 72
  - parshad_name: string
  - status: "TODO"
  - tracking_url: string
rls_verified: true
```

---

> **Privacy:** never send real citizen data or secrets through OmniRoute or free AI services.

## 4. Hybrid Credit-Saving Setup (OmniRoute + Model Routing)

To conserve Claude credits while running `/goal` nonstop:
1. Run **OmniRoute** locally (`npm install -g omniroute && omniroute`, default `http://localhost:20128`).
2. Configure a `jnn-free-combo` fallback stack in OmniRoute combining free tiers of **OpenRouter, Groq, Nvidia NIM, and Mistral**.
3. Route tasks intelligently:
   - **Claude (Direct / Frontier Model):** Architecture decisions, UI/UX Art Direction, complex React/Polaris views, Security & PR QC.
   - **Google Antigravity:** Core FastAPI logic, SQL/PostGIS migrations, SLA state machine, Pipecat Voice AI pipeline.
   - **OmniRoute (`jnn-free-combo`):** Seed scripts, repetitive Pydantic schemas, unit test boilerplate, i18n Hindi JSON translations, and changelog summaries.

### Sample `.claude/settings.local.json` (When Using OmniRoute Mode)
```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "http://localhost:20128",
    "ANTHROPIC_AUTH_TOKEN": "<YOUR_OMNIROUTE_LOCAL_KEY>",
    "ANTHROPIC_MODEL": "jnn-hybrid-combo",
    "ANTHROPIC_SMALL_FAST_MODEL": "jnn-free-combo"
  }
}
```

---

## 5. Active Task Queue (Bridge Scratchpad)

| Ticket | Assigned To | Branch | Handoff Note | Status |
| :--- | :--- | :--- | :--- | :--- |
| `JNN-001` | Claude | `feat/claude-JNN-001-monorepo` | Initialize monorepo, docs, and branch protection | `READY_FOR_QC` |
| `JNN-002` | Antigravity | `feat/ag-JNN-002-docker` | Waiting on `JNN-001` merge | `BACKLOG` |
| `JNN-004` | Antigravity | `feat/ag-JNN-004-schema` | Turn `database/*.sql` into Alembic; keep all tests passing | `BACKLOG` |
| `JNN-007` | Claude | `feat/claude-JNN-007-polaris` | Build Shopify Polaris Tailwind tokens & shell | `BACKLOG` |

---

## 6. Handoff to Antigravity (2 Dec 2026)

Work on a `feat/ag-*` branch. Open a pull request. Do not push to `main`. Use test data only.

### JNN-002: Docker services
- **Make:** `infra/docker-compose.yml` with PostgreSQL 18 + PostGIS 3.6, Redis 7, SeaweedFS and Traefik.
- **Watch out:** the PostgreSQL 18 image keeps its data under `/var/lib/postgresql`, not `/var/lib/postgresql/data`.
- **Rules:** exact image versions; passwords only from `.env`; add their names to `.env.example`; on a developer PC, open ports on `127.0.0.1` only.
- **Done when:** every service is healthy, and data is still there after `docker compose down` and `up`.

### JNN-004 and JNN-005: database in the API
- **Make:** Alembic migrations in `apps/api/migrations` from `database/01`, `02` and `03`, in that order. Keep the meaning the same.
- **Accounts:** a setup account runs migrations. The API logs in as `jnn_app`, guest requests as `jnn_public`, jobs as `jnn_jobs`. None of these three may be a superuser or skip RLS.
- **Each request:** set `app.user_id` with `set_config(..., true)` inside one transaction.
- **Done when:** `database/tests/isolation_test.sql` passes on PostgreSQL 18, and a test proves a reused connection does not keep the last user.

### JNN-045: many users at once
- **Done when:** 50 complaints sent together get unique numbers, nobody goes over `max_open`, and the same `idempotency_key` sent 20 times makes one ticket.

