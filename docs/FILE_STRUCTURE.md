# Monorepo File & Folder Structure — Jaipur Nagar Nigam (JNN)

This structure is optimized for clean separation of concerns between **Agent Claude** (Frontend, UI/UX, Docs, Dev Portal, QC) and **Agent Google Antigravity** (FastAPI Backend, DB/PostGIS, SLA Engine, Voice AI Pipeline).

**Now:** `JNN-001` created the base. Folders below that do not exist yet come with later tickets. The original documents are in `archive/v1.0/`.

```text
jaipur-nagar-nigam/
├── .claude/                              # Claude Code configuration & local agent skills
│   ├── settings.local.json               # OmniRoute hybrid gateway & model combo config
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
│   ├── DESIGN.md                         # Shopify Polaris-inspired UI/UX & Motion Guide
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
│   ├── web/                              # [OWNER: Claude] Next.js 16 + TypeScript + Tailwind v4
│   │   ├── public/
│   │   │   ├── geojson/jaipur_150_wards.geojson
│   │   │   └── locales/                  # en.json, hi.json, hinglish.json
│   │   ├── src/
│   │   │   ├── app/
│   │   │   │   ├── (public)/             # Guest-accessible pages (No login)
│   │   │   │   │   ├── page.tsx          # Interactive Homepage + City Stats + Quick Complain
│   │   │   │   │   ├── complain/page.tsx # 30-sec Guest Complaint Form + Auto Ward Lookup
│   │   │   │   │   ├── track/page.tsx    # Live Ticket Tracker (ID / Mobile OTP)
│   │   │   │   │   ├── approve/[token]/  # One-tap Citizen Closure Approval & Rating
│   │   │   │   │   ├── ward/[wardNo]/    # Public Parshad Profile + Events Gallery
│   │   │   │   │   ├── survey/[slug]/    # Public Citizen Survey Form
│   │   │   │   │   └── talk-to-neha/     # Phase 2: Google Meet-style WebRTC Voice Call UI
│   │   │   │   ├── (auth)/login/         # Role-based Admin / Parshad / Worker Login
│   │   │   │   ├── (dashboard)/          # Shopify Polaris-themed Workspace Shell
│   │   │   │   │   ├── layout.tsx        # Dark Sidebar + Top Command Bar + Light Canvas
│   │   │   │   │   ├── nigam/            # Nagar Nigam Admin (150 Wards, Parshads, Surveys)
│   │   │   │   │   ├── parshad/          # Parshad Dashboard (Kanban, List, Workers, Events, Directory)
│   │   │   │   │   ├── worker/           # Mobile-first Field Worker Task Queue & Photo Upload
│   │   │   │   │   └── messages/         # Real-time Internal Communication & Call Logs
│   │   │   │   └── dev/                  # [DEV_ADMIN ONLY] Built-in Development Portal
│   │   │   │       ├── page.tsx          # Live Roadmap, Phases & Ticket Board
│   │   │   │       ├── design-guide/     # Interactive Polaris Component & Token Showcase
│   │   │   │       ├── system/           # Health, RLS Verification, OmniRoute & Queue Metrics
│   │   │   │       └── voice-lab/        # Phase 2: Hinglish Audio QA & Training Export
│   │   │   ├── components/
│   │   │   │   ├── polaris/              # Polaris-styled Cards, IndexTable, Badges, Drawers, TopBar
│   │   │   │   ├── kanban/               # Jira-style Drag-and-Drop Ticket Board (@dnd-kit)
│   │   │   │   ├── map/                  # Interactive Jaipur 150-Ward MapLibre/Leaflet Picker
│   │   │   │   └── voice/                # WebRTC Meet-style Audio Visualizer & Live Transcript
│   │   │   ├── lib/                      # API client, Zod schemas, Auth hooks, i18n utils
│   │   │   └── styles/globals.css        # Polaris Design Tokens & Tailwind theme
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
│   │   │   │   └── workbook_export.py    # Automated Excel / CSV / Google Sheets sync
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