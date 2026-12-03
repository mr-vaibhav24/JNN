# Monorepo File & Folder Structure — Jaipur Nagar Nigam (JNN)

This structure is optimized for clean separation of concerns between **Agent Claude** (Frontend, UI/UX, Docs, Dev Portal, QC) and **Agent Google Antigravity** (FastAPI Backend, DB/PostGIS, SLA Engine, Voice AI Pipeline).

**Now:** `JNN-001` created the base. Folders below that do not exist yet come with later tickets. The original documents are in `archive/v1.0/`.

```text
jaipur-nagar-nigam/
├── .claude/                              # Claude Code configuration & local agent skills
│   ├── commands/
│   │   ├── goal.md                       # /goal autonomous nonstop execution command
│   │   ├── qc-review.md                  # /qc-review PR inspection & main merge checklist
│   │   └── sync-roadmap.md               # /sync-roadmap updates ROADMAP.md & /dev JSON
│   └── skills/                           # ui-ux-pro-max, graphify, superpowers, emil-design-eng, ralph-loop, taste-skill
│
├── .github/
│   ├── workflows/
│   │   ├── ci-web.yml                    # Next.js lint, typecheck, Playwright E2E
│   │   ├── ci-api.yml                    # FastAPI pytest, Ruff, Alembic check, RLS tests
│   │   └── ci-security.yml               # OWASP Semgrep, Trivy Docker scan, dependency audit
│   ├── coderabbit.yaml                   # CodeRabbit PR review rules & OWASP checklist
│   └── CODEOWNERS                        # Main branch protection rules
│
├── database/                             # Tested SQL design, security rules and tests
├── docs/                                 # Master Project Documentation (Single Source of Truth)
│   ├── PRD.md                            # Product Requirements Document
│   ├── DATABASE.md                       # Database design
│   ├── ARCHITECTURE.md                   # System Architecture, ERD, RLS & OWASP Security
│   ├── FILE_STRUCTURE.md                 # This file
│   ├── DESIGN.md                         # Design rules: the Pink City look
│   ├── UI_PLAN.md                        # Every screen of the website
│   ├── ROADMAP.md                        # Phased Roadmap & Ticket Board (powers /dev)
│   ├── RESEARCH.md                       # Jaipur JMC research, comparative analysis & AI stack
│   ├── RULES.md                          # Coding, Git, Security & /goal standards
│   ├── COMPANIES.md                      # SMS, WhatsApp and telephone companies
│   ├── WARDS.md                          # Loading the official ward file
│   ├── OWNER.md                          # What only the owner can do, letter and permission sentences
│   ├── AGENT_BRIDGE.md                   # Claude <-> Google Antigravity handoff protocol
│   └── MEMORY.md                         # Project status, MoM, decisions & open questions
│
├── apps/
│   ├── web/                              # [OWNER: Claude] The website: Next.js 16, TypeScript, Tailwind 4
│   │   ├── public/
│   │   │   ├── icon.svg, mic.js          # Website picture; microphone for Neha
│   │   │   └── list.css                  # Scrollbar inside an open drop-down list
│   │   ├── e2e/                          # Page tests with the real server (run on GitHub)
│   │   ├── src/
│   │   │   ├── app/
│   │   │   │   ├── globals.css           # Colours, shapes, scrollbars, drop-down lists
│   │   │   │   ├── page.tsx              # Home: the palace and its lit windows
│   │   │   │   ├── complain/             # Complaint in four short steps
│   │   │   │   ├── track/, approve/      # Follow a complaint; the citizen's answer
│   │   │   │   ├── talk-to-neha/, call-back/
│   │   │   │   ├── services/, wards/, ward/, events/, survey/, help/, about/, privacy/
│   │   │   │   ├── login/                # Staff login
│   │   │   │   ├── staff/                # Parshad and Nagar Nigam pages
│   │   │   │   ├── worker/               # Worker pages
│   │   │   │   └── dev/                  # Roadmap, style guide, health, voice lab (not on the live website)
│   │   │   ├── components/
│   │   │   │   ├── polaris/              # Shared parts: buttons, boxes, tables, question box, messages
│   │   │   │   ├── palace.tsx, logo.tsx  # Pink City drawings
│   │   │   │   ├── dropdown.tsx          # Menu in the head of the page
│   │   │   │   └── theme.tsx             # Language and light or dark for the whole page
│   │   │   ├── lib/                      # Server calls, small helpers and their tests
│   │   │   └── locales/                  # Every word: en.json, hi.json
│   │   ├── Dockerfile
│   │   └── package.json
│   │
│   ├── api/                              # [OWNER: Google Antigravity] FastAPI (Python 3.12)
│   │   ├── app/
│   │   │   ├── main.py                   # App factory, CORS, Security Headers, Lifespan
│   │   │   ├── core/
│   │   │   │   ├── config.py             # Pydantic Settings (.env)
│   │   │   │   ├── security.py           # JWT, Argon2id, AES-256-GCM PII crypto, OTP
│   │   │   │   ├── database.py           # Async SQLAlchemy + PostgreSQL RLS session setter
│   │   │   │   └── rate_limit.py         # Redis sliding-window rate limiter
│   │   │   ├── models/                   # SQLAlchemy 2.0 + PostGIS ORM models
│   │   │   │   ├── geography.py          # Zone (13), Ward (150), Locality lookup
│   │   │   │   ├── user.py               # DevAdmin, NigamAdmin, Parshad, Worker
│   │   │   │   ├── citizen.py            # Ward-isolated Citizen Directory
│   │   │   │   ├── ticket.py             # Ticket, TicketLog, Attachment, Escalation
│   │   │   │   ├── event.py              # Parshad Events & Public Achievements
│   │   │   │   ├── survey.py             # Surveys & SurveyResponses
│   │   │   │   ├── communication.py      # Messages & AI Call Logs
│   │   │   │   └── audit.py              # Immutable OWASP Security Audit Logs
│   │   │   ├── schemas/                  # Pydantic v2 Request/Response DTOs
│   │   │   ├── routers/                  # Versioned REST + WS endpoints (/api/v1/...)
│   │   │   │   ├── public.py             # Guest complaint, ward lookup, tracking, approval
│   │   │   │   ├── auth.py               # Login, Refresh, OTP, Me
│   │   │   │   ├── nigam.py              # City-wide admin, Parshad CRUD, Impersonation
│   │   │   │   ├── parshad.py            # Ward dashboard, Kanban transitions, Workers, Events
│   │   │   │   ├── worker.py             # Assigned jobs, Before/After proof upload
│   │   │   │   ├── directory.py          # RLS-scoped Citizen Directory + CSV export
│   │   │   │   ├── surveys.py            # Survey builder & analytics
│   │   │   │   ├── chat.py               # WebSocket real-time channel
│   │   │   │   └── dev_portal.py         # Dev Admin roadmap parser, health, audit metrics
│   │   │   ├── services/
│   │   │   │   ├── auto_assign.py        # Ward + Category + Least-Load Worker router
│   │   │   │   ├── sla_engine.py         # Reminder 1 -> Reminder 2 -> Parshad Escalation
│   │   │   │   ├── notifications.py      # WhatsApp Cloud API + India DLT SMS adapter
│   │   │   │   ├── storage.py            # SeaweedFS S3 pre-signed URLs + safe image sanitizer
│   │   │   │   └── workbook_export.py    # Excel and CSV files
│   │   │   └── workers/                  # Procrastinate async tasks & Beat scheduler
│   │   ├── migrations/                   # Alembic SQL + RLS policy migrations
│   │   ├── scripts/seed_jaipur.py        # Seeds official zones and wards (test data until received), Categories, Demo users
│   │   ├── tests/                        # Pytest suite (incl. strict cross-ward RLS tests)
│   │   ├── Dockerfile
│   │   └── pyproject.toml
│   │
│   ├── speech/                           # Neha's hearing and speaking (own program, port 8002)
│   │   ├── speech/                       # ears.py, voice.py, models.py (download), measure.py
│   │   └── tests/
│   │
│   └── voice-ai/                         # Neha (port 8001)
│       ├── agent/
│       │   ├── main.py                   # One live connection for each call
│       │   ├── line.py                   # The website and the telephone (Exotel)
│       │   ├── neha.py                   # The conversation; saves only after a clear yes
│       │   ├── tools.py                  # The only three tools
│       │   ├── hindi.py                  # Numbers and yes/no in Hindi, Hinglish and English
│       │   ├── turns.py                  # When the caller starts and stops speaking
│       │   ├── speech.py, record.py      # Link to apps/speech; sound recordings
│       │   ├── llm.py                    # Optional language model on our own server
│       │   └── training.py               # Training files from checked calls
│       └── tests/
│
├── infra/
│   ├── docker-compose.yml                # Full stack (web, api, worker, pg, redis, seaweedfs)
│   ├── docker-compose.live.yml           # The live server
│   └── traefik/                          # Reverse proxy, TLS, OWASP security headers
│
├── .env.example                          # Documented environment template (NO secrets!)
└── README.md                             # Quickstart & architecture summary
```