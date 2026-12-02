# Project Memory, Status Tracker & Minutes of Meeting (MoM)

> **Purpose:** Persistent institutional memory for humans and AI agents (`Claude` & `Google Antigravity`). Always read this file at the start of every session and append decisions/progress before ending.

---

## 1. Current Project Snapshot

- **Project Name:** Jaipur Nagar Nigam (JNN) — Civic Grievance & AI Voice Redressal Platform
- **Current Stage:** `PHASE 0 — MASTER DOCUMENTATION COMPLETE (READY FOR IMPLEMENTATION)`
- **Active Goal (`/goal`):** Initialize Phase 0 Foundation (`JNN-001` → `JNN-008`)
- **Completion Progress:**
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

---

## 3. Open Questions & Pending User Inputs

1. **Google Form Reference (`https://tinyurl.com/JanSevakWard44`):**
   - *Status:* Pending manual paste (the shortened Google Form URL was not accessible to automated web browsing).
   - *Action Needed:* Paste the exact form questions/options here so Claude can verify 100% alignment with `JNN-011` and `JNN-013` (Complaint Categories, Sub-Categories, and Citizen Directory fields).
2. **India Telephony & Messaging Providers (For Live Production):**
   - Confirm preferred Indian DLT SMS provider (`MSG91` vs `Fast2SMS`), WhatsApp Business API account, and PSTN Telephony provider (`Exotel` vs `Plivo`) when moving to Phase 3/4. (Until then, mock adapters will power local dev & E2E testing.)
3. **Jaipur Ward GeoJSON Boundary File:**
   - Source official 2025–2026 150-ward GeoJSON boundaries (or start with approximate Jaipur 150-ward polygons + exact Mohalla/Colony lookup table in `seed_jaipur.py`).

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