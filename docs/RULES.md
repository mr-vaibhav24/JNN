# Project Rules, Coding Standards & Autonomous `/goal` Protocol

> **Applies To:** Human Developers, Agent Claude, and Agent Google Antigravity. Violation of any **CRITICAL** rule blocks PR merge.

---

## 1. Git & Branch Protection Rules (CRITICAL)

1. **Exclusive `main` Branch Ownership:**
   - ONLY **Agent Claude** may push directly to `main` or merge into it, after all local checks pass. Never force-push. If CI fails afterwards, fix it first.
   - Work from other agents still needs a PR, green CI and Claude's review.
   - **Google Antigravity** and all auxiliary agents MUST NEVER commit, push or merge to `main`.
2. **Branch Naming Convention:**
   - Claude (Frontend / UI / Docs / Integration): `feat/claude-JNN-XXX-short-desc` or `fix/claude-...`
   - Antigravity (Backend / DB / AI / Workers): `feat/ag-JNN-XXX-short-desc` or `fix/ag-...`
3. **Conventional Commits:**
   - Format: `feat(tickets): JNN-012 implement ward-category least-load auto-assign`
   - Prefixes: `feat`, `fix`, `sec`, `docs`, `refactor`, `test`, `chore`.
4. **Small, Reviewable PRs:** One ticket = one focused Pull Request referencing `JNN-XXX`.

---

## 2. Security & OWASP Non-Negotiable Rules (CRITICAL)

1. **Zero Secrets in Code:** Never commit `.env`, API keys, DB passwords, or private tokens. Always read from environment variables and document keys in `.env.example`.
2. **Mandatory Ward RLS Enforcement:** Every backend endpoint touching `tickets`, `citizens`, `workers`, or `ai_call_logs` MUST set the user for **one transaction only**: `set_config('app.user_id', id, true)`. Never use a session-wide setting. Never rely solely on `WHERE ward_id = ...` in Python code without RLS backing it.
3. **No Self-Closure of Tickets:** Neither Field Workers nor Parshads may directly transition a ticket to `CLOSED` via standard workflow—only Citizen Confirmation (`approval_token`) or the 72h Auto-Close job (or audited Admin Override with mandatory reason).
   Ticket states change only through the functions in `database/02_functions.sql`. Every database change must pass `database/tests/`, and every new table needs forced RLS.
4. **Safe File Uploads:** Validate file magic bytes (JPEG/PNG/WebP/WAV/MP3 only), cap size (`<= 5MB` images), strip EXIF metadata after extracting GPS coordinates, store in private SeaweedFS bucket.
5. **AI Voice Guardrails:** Neha's LLM tool registry may ONLY expose `lookup_ward_by_locality`, `create_guest_ticket`, and `check_ticket_status`. No destructive or cross-ward admin tools may ever be bound to the Voice AI.

---

## 3. Code Quality Standards

### Frontend (`apps/web`)
- Strict TypeScript (`"strict": true`, zero `any` types).
- All user-facing strings must be i18n-ready (English + Hindi keys in `locales/`).
- Every admin table/card must reuse `components/polaris/` primitives (do not invent inconsistent styling).
- Accessibility: keyboard navigable, ARIA labels on icon buttons, WCAG AA contrast.

### Backend (`apps/api` & `apps/voice-ai`)
- Python 3.12+ with full type hints, checked by `ruff` and `mypy`.
- All DB queries async (`AsyncSession`); avoid N+1 queries (use `selectinload` / `joinedload`).
- Every new API route requires:
  1. Pydantic v2 request & response schemas
  2. Unit/integration `pytest` covering happy path + unauthorized/cross-ward negative test
  3. Proper HTTP status codes and structured JSON errors

---

## 4. The `/goal` Autonomous Nonstop Execution Protocol (`ralph-loop`)

When the user issues a `/goal <objective>` command (e.g., `/goal complete Phase 1 tickets JNN-009 through JNN-016`), the active agent enters an **autonomous nonstop execution loop**:

```text
LOOP UNTIL GOAL_COMPLETE OR CIRCUIT_BREAKER_TRIGGERED:
  1. READ docs/MEMORY.md, docs/ROADMAP.md, and docs/AGENT_BRIDGE.md.
  2. SELECT next eligible ticket matching your agent role with all dependencies DONE.
  3. UPDATE ticket status to IN_PROGRESS in docs/ROADMAP.md.
  4. PLAN briefly (cite exact files to create/edit via Graphify graph).
  5. IMPLEMENT cleanly following docs/RULES.md & docs/DESIGN.md.
  6. VERIFY locally:
     - Frontend: pnpm typecheck && pnpm lint && pnpm build + Playwright visual check
     - Backend: pytest (including RLS isolation tests) && ruff check
  7. COMMIT on feature branch & OPEN/UPDATE PR.
  8. UPDATE docs/ROADMAP.md (READY_FOR_QC or DONE if Claude merging) + log summary in docs/MEMORY.md.
  9. CONTINUE immediately to the next ticket without waiting for manual prompt!
```

### Mandatory Circuit Breakers (When `/goal` MUST Pause and Ask Human)
- Missing external credentials (e.g., live Exotel/Plivo telephony key or Meta WhatsApp token) → mock cleanly behind an adapter interface, log blocker in `docs/MEMORY.md`, and continue other tickets.
- Same test/build fails **3 consecutive attempts** → log root cause in `MEMORY.md` and pause rather than burning tokens infinitely.
- Architectural scope conflict or security risk detected.
- Official data, licence or permission is missing. Use clearly marked test data, or stop.
- **Never** put real citizen data in AI prompts, memory files, test data or free LLM services.