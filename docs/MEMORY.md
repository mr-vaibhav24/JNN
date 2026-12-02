# Project Memory, Status Tracker & Minutes of Meeting (MoM)

> **Purpose:** Persistent institutional memory for humans and AI agents (`Claude` & `Google Antigravity`). Always read this file at the start of every session and append decisions/progress before ending.

---

## 1. Current Project Snapshot

- **Project Name:** Jaipur Nagar Nigam (JNN) — Civic Grievance & AI Voice Redressal Platform
- **Current Stage:** `STEP 1 DONE — DOCUMENTS CORRECTED, DATABASE DESIGNED AND TESTED`
- **Active Goal (`/goal`):** Step 2 of the roadmap: set up the project, database and security
- **Completion Progress:** `2 / 45 tickets` (`JNN-007`, `JNN-038`)
  - Phase 0 (Foundation & Dev Portal): `0 / 8 tickets`
  - Phase 1 (Core Guest Complaint & Closure Loop): `0 / 8 tickets`
  - Phase 2 (Shopify Admin, Parshad Kanban & Directory): `0 / 6 tickets`
  - Phase 3 (SLA Escalation, Chat & Surveys): `0 / 5 tickets`
  - Phase 4 (Phase 2 AI — "Neha" Hinglish Voice Agent): `0 / 7 tickets`
  - Phase 5 (Voice Training Lab, OWASP Audit & Launch): `0 / 3 tickets`

---

## 2. Architecture & Product Decisions Log (ADR Summary)

| Date | Decision ID | Decision | Rationale |
| :--- | :--- | :--- | :--- |
| Nov 2026 | `ADR-001` | Model Jaipur as **1 Unified Corporation, 13 Zones, 150 Wards** | Matches official Nov 2025 Greater+Heritage merger and 2026 delimitation. |
| Nov 2026 | `ADR-002` | **Next.js 15 + Tailwind v4 (Shopify Polaris Theme)** for Frontend | Fast SSR public portal + crisp, trustworthy Shopify Admin dashboard experience. |
| Nov 2026 | `ADR-003` | **FastAPI (Python 3.12) + PostgreSQL 16 + PostGIS** for Backend | Unifies core API and Python Voice AI stack; PostGIS enables GPS auto-ward lookup. |
| Nov 2026 | `ADR-004` | Enforce Ward Isolation via **PostgreSQL Row-Level Security (RLS)** | Guarantees Parshads can never access another ward's tickets or Citizen Directory even under app bugs. |
| Nov 2026 | `ADR-005` | Phase 2 "Neha" built on **Pipecat/LiveKit + AI4Bharat IndicConformer + IndicF5/hinglish-tts + Plivo/Exotel** | Open-source, natural Hinglish code-mixing, supports WebRTC + PSTN calls, and allows self-training on Jaipur recordings. |
| Nov 2026 | `ADR-006` | **Claude = Lead/UI/QC/Main Branch**; **Antigravity = Backend/Logic/AI** + **OmniRoute** | Maximizes quality and speed while minimizing paid token burn. |
| Dec 2026 | `ADR-007` | **Next.js 16, PostgreSQL 18, SeaweedFS, Procrastinate.** Updates ADR-002, 003 and 005. | Older choices are ending support, archived, or can lose jobs. |
| Dec 2026 | `ADR-008` | Database finds role and ward from the user ID; forced RLS; three accounts. Strengthens ADR-004. | The first RLS sample had gaps. |
| Dec 2026 | `ADR-009` | Ticket changes only through database functions | Stops anyone closing their own ticket. |
| Dec 2026 | `ADR-010` | Ward and Parshad history; ticket number without ward | Wards and Parshads change; tickets can move. |
| Dec 2026 | `ADR-011` | One-ward pilot first; Neha last | Smaller risk. |
| Dec 2026 | `ADR-012` | **Only Claude may push directly to `main`.** Other agents use PRs. | Project Owner's decision. |

---

## 3. Open Questions & Pending User Inputs

1. **Google Form Reference (`https://tinyurl.com/JanSevakWard44`):**
   - *Status:* Pending manual paste (checked 2 Dec 2026: the form needs sign-in, error 401).
   - *Action Needed:* Paste the exact form questions/options here so Claude can verify 100% alignment with `JNN-011` and `JNN-013` (Complaint Categories, Sub-Categories, and Citizen Directory fields).
2. **India Telephony & Messaging Providers (For Live Production):**
   - Confirm preferred Indian DLT SMS provider (`MSG91` vs `Fast2SMS`), WhatsApp Business API account, and PSTN Telephony provider (`Exotel` vs `Plivo`) when moving to Phase 3/4. (Until then, mock adapters will power local dev & E2E testing.)
3. **Jaipur Ward GeoJSON Boundary File:**
   - Source official 2025–2026 150-ward GeoJSON boundaries (approximate maps may be used for tests only, never real routing).
4. **Official zones, Parshads and permission:** needed before the pilot. 13 zones is not confirmed.
5. **Docker on this PC:** virtualization is off and WSL is missing. Needed for `JNN-002`.
6. **Keep-times:** how long should recordings and citizen data be kept?

---

## 4. Minutes of Meeting (MoM)

### MoM #001 — Vision Discovery & Master Blueprint Creation (26 Nov 2026)
- **Attendees:** Project Owner, Lead Architect
- **Key Outcomes:**
  - Validated full product vision covering 5 roles (`Developer Admin`, `Nagar Nigam Admin`, `Parshad Admin`, `Field Worker`, `Guest Citizen`).
  - Confirmed zero-login guest complaint experience with SMS/WhatsApp tracking and mandatory Citizen Closure Approval.
  - Defined automated SLA workflow: Auto-Assign → Reminder #1 → Reminder #2 → Auto-Escalate to Parshad for Reassignment.
  - Designed Phase 2 "Neha" Hinglish Voice AI supporting both Google Meet-style portal calls and PSTN helpline/outbound reminder calls, plus continuous open-source voice model fine-tuning.
  - Generated full 9-file Master Documentation Suite (`RESEARCH.md`, `PRD.md`, `ARCHITECTURE.md`, `FILE_STRUCTURE.md`, `ROADMAP.md`, `DESIGN.md`, `RULES.md`, `AGENT_BRIDGE.md`, `MEMORY.md`).
- **Next Immediate Action:** Drop `docs/` into the Git repository, paste exact fields from `JanSevakWard44` into Section 3 above, and kick off `/goal Phase 0` starting with `JNN-001`.

### MoM #002 — Plan Correction and Database Design (2 Dec 2026)
- **Decision:** Project Owner approved the recommended fixes.
- **Done:** 9 documents updated; database SQL and tests written. Originals are in `archive/v1.0/`.
- **Test result:** 60 of 60 checks passed (PostgreSQL 19, PGlite). Security was broken on purpose in 7 ways; all 7 were caught.
- **Not tested:** PostgreSQL 18, many users at once, large data, real ward maps.
- **Next:** Step 2 in the roadmap, starting with `JNN-001`.

### MoM #003 — Project Setup and Waims-2 (2 Dec 2026)
- **JNN-001:** built and checked on this PC. Not done: GitHub repo, protected `main`, and a first CI run on GitHub.
- **Decision:** Project Owner asked to reuse the ideas from their old project, Waims-2: dashboard, design system, Shopify-like style guide page and dev roadmap. Applies to `JNN-007` and `JNN-008`.
- **Waims-2 licence:** WAIMS owns that code and does not allow copying without written permission. JNN reuses ideas only; all JNN code is new.
- **Built:** shared page parts, `/dev/style-guide`, `/dev/roadmap` (reads `ROADMAP.md`) and a sample `/dev/dashboard`. Dev pages return 404 in production.

### MoM #004 — Goal run (2 Dec 2026)
- **JNN-007:** done; GitHub checks passed. Added table sorting, row ticking, and messages with Undo.
- **JNN-008:** added a server health page. Login waits for `JNN-009`.
- **Handoff:** instructions for `JNN-002`, `JNN-004`, `JNN-005` and `JNN-045` are in `AGENT_BRIDGE.md`, section 6.
- **Pilot step:** blocked until those backend tickets are done.
