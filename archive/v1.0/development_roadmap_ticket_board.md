# Master Development Roadmap & Ticket Board — Jaipur Nagar Nigam

> **Purpose:** Single source of truth for both human developers, the `/dev` Development Page, and the **Claude ↔ Google Antigravity** multi-agent workflow.  
> **Status Legend:** `BACKLOG` | `IN_PROGRESS` | `READY_FOR_QC` | `CHANGES_REQUESTED` | `DONE`

---

## Executive Timeline Overview

| Phase | Name | Focus Area | Target Sprint |
| :--- | :--- | :--- | :--- |
| **Phase 0** | **Foundation, Docker, Security & Agent Ops** | Monorepo, Docker, PostgreSQL+PostGIS+RLS, OmniRoute, CI/CD, `/dev` Portal | Week 1 |
| **Phase 1** | **Core Civic Grievance Engine (MVP)** | Guest Filing, 150-Ward Auto-Lookup, Auto-Assign, Citizen Approval Loop | Weeks 2–3 |
| **Phase 2** | **Shopify-Grade Dashboards & Kanban** | Nagar Nigam Admin, Parshad Dashboard (Kanban+List), Events, Citizen Directory | Weeks 4–5 |
| **Phase 3** | **SLA Automation, Messaging & Surveys** | 2-Reminder Escalation Engine, WhatsApp/SMS, Internal Chat, Surveys | Week 6 |
| **Phase 4** | **Phase 2 AI — "Neha" Hinglish Voice Agent** | WebRTC Meet-Style Call, PSTN Telephony, Outbound Reminders, Workbook Sync | Weeks 7–9 |
| **Phase 5** | **Voice Training Flywheel, OWASP Audit & Launch** | Audio QA Lab, Fine-Tuning Pipeline, Penetration Testing, Jaipur Pilot Launch | Week 10 |

---

## Phase 0: Foundation, Docker, Security & Dev Portal

| Ticket ID | Title | Owner | Priority | Dependencies | Status | Acceptance Criteria |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `JNN-001` | Initialize Monorepo (`apps/web`, `apps/api`, `apps/voice-ai`) & Git Branch Rules | **Claude** | P0 | None | `BACKLOG` | Monorepo boots cleanly; `main` protected; `.gitignore`, `.env.example`, CodeRabbit config committed. |
| `JNN-002` | Docker Compose Infrastructure (Postgres 16+PostGIS, Redis 7, MinIO, Traefik) | **Antigravity** | P0 | `JNN-001` | `BACKLOG` | `docker compose up -d` starts all services healthy with persistent volumes and zero hardcoded secrets. |
| `JNN-003` | OmniRoute Local Hybrid LLM Gateway + Claude Skills Setup | **Claude** | P0 | `JNN-001` | `BACKLOG` | `.claude/settings.local.json` configured; fallback free combo tested; `/goal` command installed. |
| `JNN-004` | Core Database Schema (Zones, 150 Wards, Users, Tickets, Citizens, Audit) + Alembic | **Antigravity** | P0 | `JNN-002` | `BACKLOG` | Migrations run cleanly; PostGIS spatial index on `wards.boundary_polygon`; PII encryption helper ready. |
| `JNN-005` | PostgreSQL Row-Level Security (RLS) Policies & Cross-Ward Isolation Pytest Suite | **Antigravity** | P0 | `JNN-004` | `BACKLOG` | Automated tests prove Parshad W72 gets `0 rows` when querying W44 tickets/directory; Nigam Admin sees all 150. |
| `JNN-006` | Jaipur Seed Script (13 Zones, 150 Wards, Locality Map, Civic Categories, Demo Accounts) | **Antigravity** | P1 | `JNN-004` | `BACKLOG` | `seed_jaipur.py` idempotently seeds 13 Zones, 150 Wards, 10+ civic categories & subcategories, demo roles. |
| `JNN-007` | Shopify Polaris-Inspired Design System Tokens & Core UI Primitives (`apps/web`) | **Claude** | P0 | `JNN-001` | `BACKLOG` | Polaris palette, typography, Sidebar Shell, IndexTable, StatusPill, Drawer, Modal ready in `components/polaris/`. |
| `JNN-008` | Built-in Developer Portal (`/dev`: Live Roadmap Board, Design Guide & System Health) | **Claude** | P1 | `JNN-007` | `BACKLOG` | `DEV_ADMIN` can view/filter all phases & tickets, preview Polaris UI components, and inspect API health. |

---

## Phase 1: Core Civic Grievance Engine (Guest Filing & Closure Loop)

| Ticket ID | Title | Owner | Priority | Dependencies | Status | Acceptance Criteria |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `JNN-009` | Auth & RBAC API (JWT + HttpOnly Refresh Cookies, OTP Login, Audit Logging) | **Antigravity** | P0 | `JNN-005` | `BACKLOG` | Secure login for DevAdmin, NigamAdmin, Parshad, Worker; Argon2id hashing; rate-limited OTP endpoints. |
| `JNN-010` | Interactive Public Homepage (Hero, Live City Stats, Quick Complain, Jaipur 150-Ward Map) | **Claude** | P0 | `JNN-007` | `BACKLOG` | Fast, mobile-first bilingual (EN/HI) homepage with interactive ward selector & smooth animations (`emil-design-eng`). |
| `JNN-011` | Guest Complaint API + Auto-Ward Detection (GPS PostGIS + Colony Fuzzy Search) | **Antigravity** | P0 | `JNN-006` | `BACKLOG` | Zero-login submission generates `JNN-W{ward}-{seq}`, sanitizes photos to MinIO, upserts Citizen Directory (with consent). |
| `JNN-012` | Auto-Assignment Engine (Ward + Category + Least-Load Worker Router) | **Antigravity** | P0 | `JNN-011` | `BACKLOG` | On creation, Copy 1 → Nigam, Copy 2 → Parshad, auto-assigns best matching Ward Worker; logs event. |
| `JNN-013` | 30-Second Guest Complaint UI (`/complain`) + Photo Upload + Auto Ward Lookup | **Claude** | P0 | `JNN-011` | `BACKLOG` | Responsive multi-step or single-screen form with cascading Category → Sub-Cat 1 → Sub-Cat 2 + instant Ticket Receipt. |
| `JNN-014` | Public Ticket Tracker (`/track`) + Live Status Timeline | **Claude** | P1 | `JNN-011` | `BACKLOG` | Citizens track by Ticket ID or Mobile+OTP; shows assigned ward, stage progress, and masked worker info. |
| `JNN-015` | Field Worker Mobile PWA (`/worker`: Task List, Geo-Tagged Before/After Proof Upload) | **Claude** | P0 | `JNN-009`, `JNN-012` | `BACKLOG` | Worker sees assigned tasks, navigates to address, uploads After-Photo, transitions status to `PENDING_APPROVAL`. |
| `JNN-016` | Citizen Closure Approval & Rating Loop (`/approve/[token]` + API) | **Antigravity** + **Claude** | P0 | `JNN-015` | `BACKLOG` | Single-use signed link lets citizen tap Approve (1–5 stars → `CLOSED`) or Reject (`REOPENED` → alerts Parshad). |

---

## Phase 2: Shopify-Grade Admin, Parshad Dashboards, Kanban & Citizen Directory

| Ticket ID | Title | Owner | Priority | Dependencies | Status | Acceptance Criteria |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `JNN-017` | Parshad Dashboard API (Ward KPIs, Kanban Board State Transitions, Worker CRUD) | **Antigravity** | P0 | `JNN-005`, `JNN-012` | `BACKLOG` | Strict ward-scoped endpoints for Total/Completed/In-Progress/Delayed KPIs and worker team management. |
| `JNN-018` | Parshad Workspace UI (Shopify-Style KPI Strip + Dual View: List/Card & Jira Kanban) | **Claude** | P0 | `JNN-017`, `JNN-007` | `BACKLOG` | Toggle seamlessly between Polaris IndexTable and `@dnd-kit` Kanban (`To Do` → `In Progress` → `Pending Approval` → `Closed`). |
| `JNN-019` | Parshad Public Profile & Events/Achievements Showcase (CMS + Public `/ward/[no]`) | **Antigravity** + **Claude** | P1 | `JNN-017` | `BACKLOG` | Parshad posts events with multi-photo galleries; immediately live on public ward page for citizens. |
| `JNN-020` | Ward-Isolated Citizen Directory (Backend Encrypted Search + Polaris Table UI) | **Antigravity** + **Claude** | P0 | `JNN-005`, `JNN-011` | `BACKLOG` | Parshad views/searches ONLY own ward's citizens (`Ward, Name, Mobile, Area`); Nigam Admin views all 150 wards; audit logged. |
| `JNN-021` | Nagar Nigam Command Center (13-Zone Heatmap, Parshad Onboarding, Goal Setting) | **Antigravity** + **Claude** | P0 | `JNN-017` | `BACKLOG` | Manage all 150 Parshads, set monthly resolution goals, view city-wide SLA breaches. |
| `JNN-022` | Nagar Nigam "Parshad Drill-Down / View-As" Mode | **Claude** + **Antigravity** | P1 | `JNN-021` | `BACKLOG` | Nigam Admin clicks any Parshad profile to inspect that Parshad's live dashboard, tickets, and directory with audit trail. |

---

## Phase 3: SLA Automation, Notifications, Chat & Citizen Surveys

| Ticket ID | Title | Owner | Priority | Dependencies | Status | Acceptance Criteria |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `JNN-023` | Celery SLA Engine (Automated Reminder #1 → Reminder #2 → Parshad Escalation) | **Antigravity** | P0 | `JNN-012` | `BACKLOG` | Configurable timers per category; after 2 unanswered reminders auto-escalates to Parshad to reassign worker. |
| `JNN-024` | India Notification Adapter (WhatsApp Cloud API + DLT SMS Templates) | **Antigravity** | P0 | `JNN-023` | `BACKLOG` | Sends Hindi/Hinglish templates for Ticket Created, Worker Assigned, Reminder 1/2, Closure Approval link. |
| `JNN-025` | Real-Time Internal Communication Channel (Nigam ↔ Parshad ↔ Worker WebSockets) | **Antigravity** + **Claude** | P1 | `JNN-009` | `BACKLOG` | Direct channels + broadcast announcements + ticket-linked worker chat threads. |
| `JNN-026` | Citizen Survey Builder & Public Survey Funnel (`/survey/[slug]`) | **Antigravity** + **Claude** | P1 | `JNN-020` | `BACKLOG` | Nigam/Parshad creates surveys; public guest responses enrich Ward Citizen Directory & populate analytics charts. |
| `JNN-027` | Automated Workbook Export Engine (Excel / CSV / Optional Google Sheets Sync) | **Antigravity** | P2 | `JNN-020` | `BACKLOG` | Scheduled & on-demand export of complaints, worker performance, and AI call records in workbook sheet format. |

---

## Phase 4: Phase 2 Advancement — "Neha" Natural Hinglish Voice AI Agent

| Ticket ID | Title | Owner | Priority | Dependencies | Status | Acceptance Criteria |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `JNN-028` | Voice AI Core Service (`apps/voice-ai` with Pipecat / LiveKit + Silero VAD) | **Antigravity** | P0 | `JNN-011` | `BACKLOG` | Sub-second turn-taking voice pipeline running in Docker with streaming audio architecture. |
| `JNN-029` | Open-Source Hinglish STT (`IndicConformer` / Faster-Whisper) + TTS (`IndicF5` / `hinglish-tts`) | **Antigravity** | P0 | `JNN-028` | `BACKLOG` | Accurate transcription of Hinglish + Hindi numbers (*bahetar* → 72) + Jaipur localities; warm natural female voice. |
| `JNN-030` | "Neha" Prompt Engineering & Strict Tool-Calling (Auto-Ticket & Ward Lookup) | **Antigravity** | P0 | `JNN-029` | `BACKLOG` | Conducts full human-like conversation, collects Name/Address/Ward/Issue, creates Ticket, speaks Ticket ID, saves audio+transcript. |
| `JNN-031` | Portal WebRTC Call UI (`/talk-to-neha` — Google Meet / MS Teams Style) | **Claude** | P0 | `JNN-030` | `BACKLOG` | Sleek browser call room with live waveform, Hinglish subtitles, mic controls, and real-time auto-filling complaint card. |
| `JNN-032` | India PSTN Telephony Integration (Plivo / Exotel Helpline + Website Callback) | **Antigravity** | P0 | `JNN-030` | `BACKLOG` | Citizens dial virtual phone number or click "Request Callback"; bridged live to Neha AI with recording stored in MinIO. |
| `JNN-033` | Automated Outbound Reminder Calls by Neha (To Worker & Parshad on SLA Delay) | **Antigravity** | P1 | `JNN-023`, `JNN-032` | `BACKLOG` | One-way polite Hinglish reminder calls triggered by Celery SLA worker; respects DND/quiet hours (8am–9pm IST). |
| `JNN-034` | Parshad & Admin Call Recording Player + Hinglish Transcript Viewer | **Claude** | P1 | `JNN-030` | `BACKLOG` | Embedded audio player & searchable transcript on Ticket Detail Drawer (strictly ward-isolated via pre-signed S3 URLs). |

---

## Phase 5: Continuous Voice Training, OWASP Hardening & Production Launch

| Ticket ID | Title | Owner | Priority | Dependencies | Status | Acceptance Criteria |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `JNN-035` | Voice AI Dataset Curation UI (`/dev/voice-lab`) & LoRA Fine-Tuning Pipeline | **Claude** + **Antigravity** | P2 | `JNN-030` | `BACKLOG` | Dev Admin reviews consent-approved Jaipur call snippets, corrects transcripts, exports training batch for STT/TTS fine-tuning. |
| `JNN-036` | Full OWASP Top 10 Security Audit, Semgrep & Penetration Test Verification | **Claude** | P0 | All Phase 1–4 | `BACKLOG` | Zero Critical/High CVEs; RLS penetration tests pass; prompt-injection tests against Neha pass; DPDP consent verified. |
| `JNN-037` | Performance Load Testing (150 Wards Concurrent Traffic) & Production Deployment | **Antigravity** + **Claude** | P0 | `JNN-036` | `BACKLOG` | Handles 500 concurrent guest submissions & 50 simultaneous Neha voice calls; automated backups & monitoring live. |