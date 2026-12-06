# Master Development Roadmap & Ticket Board — Jaipur Nagar Nigam

> **Purpose:** Single source of truth for both human developers, the `/dev` Development Page, and the **Claude ↔ Google Antigravity** multi-agent workflow.  
> **Status Legend:** `BACKLOG` | `IN_PROGRESS` | `READY_FOR_QC` | `CHANGES_REQUESTED` | `DONE` | `DROPPED` (not wanted any more; not counted)

---

## Build Order (v2.0)

Build and prove one thing at a time. The old "10 weeks for everything" plan is dropped. Set dates after Step 3.

| Step | Goal | Tickets | Move on when |
| :---: | :--- | :--- | :--- |
| 1 | Correct documents and design database | `JNN-038` | **Done** |
| 2 | Set up project, database and security | 001, 002, 004–007, 009, 045 | Tests pass on PostgreSQL 18 |
| 3 | One full journey: complaint → worker → citizen | 011–016, 023, 039, 042 | Journey works from start to end |
| 4 | Pilot in **one ward** | 017, 018, 020, 024, 036 (pilot check), 040, 041, 043, 044 | Real users succeed; official data and permission received |
| 5 | More dashboards, chat, surveys | 008, 010, 019, 021, 022, 025–027 | Pilot problems fixed |
| 6 | Neha voice | 028–035, 053–057 | Licences, consent and voice tests pass |
| 7 | Full security, load test and launch | 036, 037 | No serious problem is open |

The owner dropped `JNN-003` (OmniRoute) on 4 December 2026. The "Phase" headings below only group tickets; **this table sets the order**.

## Added Tickets

| Ticket ID | Title | Owner | Priority | Dependencies | Status | Acceptance Criteria |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `JNN-038` | Database design, security rules and tests | **Claude** | P0 | None | `DONE` | 60 checks pass on PGlite; 7 deliberate breaks are caught. |
| `JNN-039` | Move tickets and merge duplicates (API and screens) | **Claude** | P0 | `JNN-011` | `DONE` | Admin approves moves; number is kept; citizen is told. |
| `JNN-040` | Consent, deletion and keep-times | **Claude** | P0 | `JNN-011` | `READY_FOR_QC` | Citizen can withdraw and ask for deletion; old data is cleared. **Left to do:** keep-times are chosen (complaints and contacts 3 years, calls and messages 1 year); the admin saves them on the page "Data keeping". Consent wording still needs approval (`docs/OWNER.md`, section 4). |
| `JNN-041` | Official ward map, zones and Parshads | **Project owner** | P0 | None | `IN_PROGRESS` | Official source is saved; every ward boundary is checked. The tool that checks and loads the file, and a guide, are built (`docs/WARDS.md`). **Left to do:** the official file. |
| `JNN-042` | Reliable alert sender | **Claude** | P0 | `JNN-011` | `DONE` | Restarting the server loses no alert. Reminders tested at real deadlines. |
| `JNN-043` | Backup and restore practice | **Claude** | P0 | `JNN-002` | `DONE` | A full restore works. |
| `JNN-044` | Written permission from the Nagar Nigam | **Project owner** | P0 | None | `BACKLOG` | Permission is received before any public launch. A draft letter is in `docs/OWNER.md`. |
| `JNN-045` | Database tests on PostgreSQL 18, with many users at once | **Claude** | P0 | `JNN-002`, `JNN-004` | `DONE` | All checks pass; no wrong or double assignment. |
| `JNN-046` | Shared look: menu, dark mode, charts, empty and loading boxes | **Claude** | P0 | `JNN-007` | `DONE` | Every staff page uses the same parts; works on a phone, in Hindi and in dark mode. The list of all screens is in `docs/UI_PLAN.md`. |
| `JNN-047` | Public pages: services, wards, news, help, about, not found | **Claude** | P1 | `JNN-010` | `DONE` | A citizen can reach every page from the menu in Hindi and English. |
| `JNN-048` | Parshad pages: overview, reports, account | **Claude** | P0 | `JNN-018` | `DONE` | The Parshad sees only the own ward; charts have a table; downloads work. |
| `JNN-049` | Admin pages: Parshads, time limits, holidays, data keeping, activity | **Claude** | P0 | `JNN-021` | `DONE` | Only a Nagar Nigam admin can change them; every change is recorded. |
| `JNN-050` | Worker pages: three task groups, bottom menu, account | **Claude** | P0 | `JNN-015` | `DONE` | All work can be done with one hand on a phone. |
| `JNN-051` | Try every citizen and worker page on real phones | **Project owner** | P0 | `JNN-013`, `JNN-015` | `BACKLOG` | Every step in `docs/OWNER.md`, section 3, works on an Android phone and an iPhone. |
| `JNN-052` | Pink City look for the whole website | **Claude** | P0 | `JNN-046` | `DONE` | Every page has the new look. The complaint form has four short steps. Drop-down lists, question boxes and scrollbars match. Works on a phone, on a computer, in Hindi and in dark mode. The rules are in `docs/DESIGN.md`. |
| `JNN-053` | Neha hears mixed Hindi and English better: two listeners and a list of place names | **Claude** | P1 | `JNN-029` | `BACKLOG` | A second listener (IndicConformer) runs next to Faster-Whisper. Ward and locality names are given to both. One writing rule for mixed sentences (Hindi words in Hindi letters, English words in English letters) is written down and used everywhere. Fewer wrong place names than today on the same test sounds. |
| `JNN-054` | Neha knows how sure she is: a confidence score and reading back | **Claude** | P1 | `JNN-053` | `IN_PROGRESS` | Each sentence gets a score from 0 to 1, made from the listeners' own certainty, whether the two listeners agree and whether the place is in the list. The score is checked against corrected calls, so 0.8 is right about 8 times in 10. Middle score: Neha reads it back and waits for a yes. Low score: she asks once more, then the call goes to the check list. The score is built from Whisper's own certainty and the place list (`apps/voice-ai/agent/sure.py`); a place for the second listener is ready. Middle score: the ward is read back. Low score: she asks once more, then a `REVIEW` line is added to the saved transcript. An unsure "yes" never files a complaint. The limits are `JNN_SURE_HIGH` and `JNN_SURE_LOW`. The tool that fits the score to corrected calls is built. **Left to do:** the second listener (`JNN-053`); fit the score on corrected calls (`JNN-055`) and then choose the limits. |
| `JNN-055` | Check list for unsure calls in the voice lab | **Claude** | P1 | `JNN-054`, `JNN-035` | `BACKLOG` | Unsure calls, calls where the two listeners disagree most, and a random 2 to 5 of 100 sure calls go to a list in `/dev/voice-lab`. The checker hears the sound, sees both texts with unsure words marked, and corrects them. Only calls with the caller's consent. Personal details are removed before training. |
| `JNN-056` | Fixed test sounds and a gate before any new speech model | **Claude** | P1 | `JNN-053` | `IN_PROGRESS` | Four fixed test sets that are never used for training: clear Hindi, telephone sound, much mixing, place names. A new model may not be worse on any of them, and wrong place and number words count most. It first runs in the shadow, then for 5 to 10 of 100 calls, and can be switched back at once. An alert when the scores suddenly change. Four test sets of computer-made sentences and the gate are built (`python -m speech.gate`, `apps/speech/testsets`). It counts wrong words, letters and places and numbers; a wrong place or number counts three times. First result with Whisper small: 4 of 10 words wrong in clear Hindi, and many place names and numbers wrong. Results are kept in `apps/speech/testsets/results` and shown on `/dev/voice-test`, where a developer can also hear Neha's Hindi and English voices and test the hearing with their own voice. Turbo against small on 100 sentences (6 December 2026): far fewer wrong places and numbers (clear Hindi 30% against 70%, telephone 41% against 61%) and fewer wrong words, but a few more wrong letters, so turbo stays the hearing model. Each set now has 25 sentences. The trial is built: the speech server can hold a second model (`JNN_SPEECH_TRIAL`); with the switch "hearing trial" on `/dev/switches`, it hears 5 of 100 calls for real (`JNN_TRIAL_SHARE`, at most 10) and the others only to compare. Turning the switch off goes back at once. If more than 35 of 100 words differ over the last 50 pieces, Neha writes an alert and stops the real calls by herself. Only counts are kept. **Left to do:** real voices, with consent. |
| `JNN-057` | Learn from corrected calls: training and a fixer for mistakes | **Claude** | P2 | `JNN-055`, `JNN-056` | `BACKLOG` | From checked calls: train Whisper with LoRA, a small fixer model (IndicBART or mT5) that reads the top 5 guesses, and a small word model for complaints. The fixer never changes numbers, and a place name must be in the list. All run on our own computers. A new version is used only after the gate in `JNN-056`. Try Piper as a second voice. Needs real calls with consent and a graphics card. |
| `JNN-058` | Official complaint categories of the Nagar Nigam, and Neha's follow-up questions | **Claude** | P0 | `JNN-030` | `DONE` | The 34 categories and 181 sub-categories of the Nigam portal are in JNN with the portal's own numbers (`docs/CATEGORIES.md`). The form, the staff pages and Neha use them. When only the kind of problem is clear, Neha asks one short question with the common choices. |
| `JNN-059` | Each ward's own page with a short link (`/W144`) | **Claude** | P1 | `JNN-048` | `IN_PROGRESS` | `/W144` opens ward 144's page: the Parshad, the ward's complaint numbers, coming and recent events, pictures, and a complaint button that fills in the ward. The Parshad changes the photo, the words, the events and up to 4 top pictures in the own panel. The link can be copied and shared. **Left to do:** the official ward and Parshad details (`JNN-041`), and the documents the owner is sending. |
| `JNN-060` | Developer switches: Neha on or off, and the speech models in use | **Claude** | P1 | `JNN-030` | `DONE` | `/dev/switches` has a Neha switch for a developer admin. Off hides every Neha link (menu, bottom bar, footer, home page, help) and the server refuses new calls (503). Every change is in the activity list. The page shows the hearing and voice models the speech server is running. Changing a model is a setting plus a restart, and only after the test sounds pass (`JNN-056`). |

---

## Phase 0: Foundation, Docker, Security & Dev Portal

| Ticket ID | Title | Owner | Priority | Dependencies | Status | Acceptance Criteria |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `JNN-001` | Initialize Monorepo (`apps/web`, `apps/api`, `apps/voice-ai`) & Git Branch Rules | **Claude** | P0 | None | `READY_FOR_QC` | Monorepo boots cleanly; `main` protected; `.gitignore`, `.env.example`, CodeRabbit config committed. **Left to do:** protect `main` (`docs/OWNER.md`, section 2). |
| `JNN-002` | Docker Compose Infrastructure (Postgres 18+PostGIS, Redis 7, SeaweedFS, Traefik) | **Claude** | P0 | `JNN-001` | `DONE` | `docker compose up -d` starts all services healthy with persistent volumes and zero hardcoded secrets. |
| `JNN-003` | OmniRoute Local Hybrid LLM Gateway + Claude Skills Setup | **Claude** | P0 | `JNN-001` | `DROPPED` | `.claude/settings.local.json` configured; fallback free combo tested; `/goal` command installed. Dropped by the owner on 4 December 2026. |
| `JNN-004` | Turn `database/*.sql` into Alembic migrations | **Claude** | P0 | `JNN-002` | `DONE` | Migrations run cleanly; PostGIS spatial index on `wards.boundary_polygon`; PII encryption helper ready. |
| `JNN-005` | PostgreSQL Row-Level Security (RLS) Policies & Cross-Ward Isolation Pytest Suite | **Claude** | P0 | `JNN-004` | `DONE` | Automated tests prove Parshad W72 gets `0 rows` when querying W44 tickets/directory; Nigam Admin sees all 150. |
| `JNN-006` | Jaipur Seed Script (13 Zones, 150 Wards, Locality Map, Civic Categories, Demo Accounts) | **Claude** | P1 | `JNN-004` | `DONE` | `seed_jaipur.py` seeds clearly marked test zones and wards (official data comes from `JNN-041`), 10+ civic categories & subcategories, demo roles. |
| `JNN-007` | Shopify Polaris-Inspired Design System Tokens & Core UI Primitives (`apps/web`) | **Claude** | P0 | `JNN-001` | `DONE` | Polaris palette, typography, Sidebar Shell, IndexTable, StatusPill, Drawer, Modal ready in `components/polaris/`. |
| `JNN-008` | Built-in Developer Portal (`/dev`: Live Roadmap Board, Design Guide & System Health) | **Claude** | P1 | `JNN-007` | `IN_PROGRESS` | `DEV_ADMIN` can view/filter all phases & tickets, preview Polaris UI components, and inspect API health. DEV_ADMIN login, server numbers and Neha's calls, minutes and cost are built. **Left to do:** the real price of one minute (after the server is chosen). |

---

## Phase 1: Core Civic Grievance Engine (Guest Filing & Closure Loop)

| Ticket ID | Title | Owner | Priority | Dependencies | Status | Acceptance Criteria |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `JNN-009` | Auth & RBAC API (JWT + HttpOnly Refresh Cookies, OTP Login, Audit Logging) | **Claude** | P0 | `JNN-005` | `DONE` | Secure login for DevAdmin, NigamAdmin, Parshad, Worker; Argon2id hashing; rate-limited OTP endpoints. |
| `JNN-010` | Interactive Public Homepage (Hero, Live City Stats, Quick Complain, Jaipur 150-Ward Map) | **Claude** | P0 | `JNN-007` | `DONE` | Fast, mobile-first bilingual (EN/HI) homepage with interactive ward selector & smooth animations (`emil-design-eng`). Homepage, city numbers and ward search are built. The ward map is built: test squares now, real borders when `JNN-041` is loaded. |
| `JNN-011` | Guest Complaint API + Auto-Ward Detection (GPS PostGIS + Colony Fuzzy Search) | **Claude** | P0 | `JNN-006` | `DONE` | Zero-login submission generates a fixed number like `JNN-0012130`, sanitizes photos to SeaweedFS, upserts Citizen Directory (with consent). |
| `JNN-012` | Auto-Assignment Engine (Ward + Category + Least-Load Worker Router) | **Claude** | P0 | `JNN-011` | `DONE` | On creation, Copy 1 → Nigam, Copy 2 → Parshad, auto-assigns best matching Ward Worker; logs event. |
| `JNN-013` | 30-Second Guest Complaint UI (`/complain`) + Photo Upload + Auto Ward Lookup | **Claude** | P0 | `JNN-011` | `DONE` | Responsive multi-step or single-screen form with cascading Category → Sub-Cat 1 → Sub-Cat 2 + instant Ticket Receipt. |
| `JNN-014` | Public Ticket Tracker (`/track`) + Live Status Timeline | **Claude** | P1 | `JNN-011` | `DONE` | Citizens track by Ticket ID or Mobile+OTP; shows assigned ward, stage progress, and masked worker info. |
| `JNN-015` | Field Worker Mobile PWA (`/worker`: Task List, Geo-Tagged Before/After Proof Upload) | **Claude** | P0 | `JNN-009`, `JNN-012` | `DONE` | Worker sees assigned tasks, navigates to address, uploads After-Photo, transitions status to `PENDING_APPROVAL`. |
| `JNN-016` | Citizen Closure Approval & Rating Loop (`/approve/[token]` + API) | **Claude** | P0 | `JNN-015` | `DONE` | Link opens a page; pressing a button sends the decision once: Approve (1–5 stars → `CLOSED`) or Reject (`REOPENED` → alerts Parshad). |

---

## Phase 2: Shopify-Grade Admin, Parshad Dashboards, Kanban & Citizen Directory

| Ticket ID | Title | Owner | Priority | Dependencies | Status | Acceptance Criteria |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `JNN-017` | Parshad Dashboard API (Ward KPIs, Kanban Board State Transitions, Worker CRUD) | **Claude** | P0 | `JNN-005`, `JNN-012` | `DONE` | Strict ward-scoped endpoints for Total/Completed/In-Progress/Delayed KPIs and worker team management. |
| `JNN-018` | Parshad Workspace UI (Shopify-Style KPI Strip + Dual View: List/Card & Jira Kanban) | **Claude** | P0 | `JNN-017`, `JNN-007` | `DONE` | Toggle seamlessly between Polaris IndexTable and `@dnd-kit` Kanban. Nobody can drag a ticket to `Closed`. Built with the browser's own drag and drop, so `@dnd-kit` is not needed. |
| `JNN-019` | Parshad Public Profile & Events/Achievements Showcase (CMS + Public `/ward/[no]`) | **Claude** | P1 | `JNN-017` | `DONE` | Parshad posts events with multi-photo galleries; immediately live on public ward page for citizens. The photo of the Parshad is built too. |
| `JNN-020` | Ward-Isolated Citizen Directory (Backend Encrypted Search + Polaris Table UI) | **Claude** | P0 | `JNN-005`, `JNN-011` | `DONE` | Parshad views/searches ONLY own ward's citizens (`Ward, Name, Mobile, Area`); Nigam Admin views all 150 wards; audit logged. |
| `JNN-021` | Nagar Nigam Command Center (13-Zone Heatmap, Parshad Onboarding, Goal Setting) | **Claude** | P0 | `JNN-017` | `DONE` | Manage all 150 Parshads, set monthly resolution goals, view city-wide SLA breaches. Zones are coloured boxes until official borders arrive. |
| `JNN-022` | Nagar Nigam "Parshad Drill-Down / View-As" Mode | **Claude** | P1 | `JNN-021` | `DONE` | Nigam Admin clicks any Parshad profile to inspect that Parshad's live dashboard, tickets, and directory with audit trail. |

---

## Phase 3: SLA Automation, Notifications, Chat & Citizen Surveys

| Ticket ID | Title | Owner | Priority | Dependencies | Status | Acceptance Criteria |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `JNN-023` | Procrastinate SLA Engine (Automated Reminder #1 → Reminder #2 → Parshad Escalation) | **Claude** | P0 | `JNN-012` | `DONE` | Configurable timers per category; working hours are respected; after 2 reminders auto-escalates to Parshad to reassign worker. |
| `JNN-024` | India Notification Adapter (WhatsApp Cloud API + DLT SMS Templates) | **Claude** | P0 | `JNN-023` | `IN_PROGRESS` | Sends Hindi/Hinglish templates for Ticket Created, Worker Assigned, Reminder 1/2, Closure Approval link. Both senders are built in the format of MSG91 (SMS) and Meta (WhatsApp), chosen on 3 December 2026, and tested with made-up companies. **Left to do:** the owner opens the accounts, registers the texts and sets the keys (`docs/COMPANIES.md`); then send a real message. |
| `JNN-025` | Real-Time Internal Communication Channel (Nigam ↔ Parshad ↔ Worker WebSockets) | **Claude** | P1 | `JNN-009` | `DONE` | Direct channels + broadcast announcements + ticket-linked worker chat threads. |
| `JNN-026` | Citizen Survey Builder & Public Survey Funnel (`/survey/[slug]`) | **Claude** | P1 | `JNN-020` | `DONE` | Nigam/Parshad creates surveys; public guest responses enrich Ward Citizen Directory & populate analytics charts. |
| `JNN-027` | Automated Workbook Export Engine (Excel / CSV / Optional Google Sheets Sync) | **Claude** | P2 | `JNN-020` | `DONE` | Scheduled & on-demand export of complaints, worker performance, and AI call records in workbook sheet format. Excel and CSV on demand and daily Excel files of complaints, workers and calls are built. Google Sheets was dropped by the owner on 4 December 2026: no data goes to Google. |

---

## Phase 4: Phase 2 Advancement — "Neha" Natural Hinglish Voice AI Agent

| Ticket ID | Title | Owner | Priority | Dependencies | Status | Acceptance Criteria |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `JNN-028` | Voice AI Core Service (`apps/voice-ai` with Pipecat / LiveKit + Silero VAD) | **Claude** | P0 | `JNN-011` | `IN_PROGRESS` | Sub-second turn-taking voice pipeline running in Docker with streaming audio architecture. Live connection, turn-taking and a typed call are built. Docker image and speed test (50 calls at once) are built. Real speech works. On a normal computer Neha answers after 3 to 5 seconds. A telephone test call on a normal computer (`scripts/phone_call_test.py`, 6 December 2026): Neha starts answering after 3 to 6 seconds (middle 4.4); hearing alone takes about 3 seconds. A shorter hearing window was 40% faster but got more ward and mobile numbers wrong in telephone sound (41% to 47%), so it is not used. **Left to do:** a server with a graphics card for about one second. |
| `JNN-029` | Open-Source Hinglish STT (`IndicConformer` / Faster-Whisper) + TTS (`Indic-Speak` or `IndicF5`) | **Antigravity** | P0 | `JNN-028` | `READY_FOR_QC` | Accurate transcription of Hinglish + Hindi numbers (*bahetar* → 72) + Jaipur localities; warm natural female voice. Built with Faster-Whisper and Kokoro, on our own computer. With a computer voice, 13 of 100 words are wrong with clear sound and 17 of 100 with telephone sound; ward numbers and mobile numbers are understood anyway. **Left to do:** real people's voices (`docs/OWNER.md`). |
| `JNN-030` | "Neha" Prompt Engineering & Strict Tool-Calling (Auto-Ticket & Ward Lookup) | **Claude** | P0 | `JNN-029` | `DONE` | Conducts full human-like conversation, collects Name/Address/Ward/Issue, creates Ticket, speaks Ticket ID, saves audio+transcript. Three tools only; a complaint is saved only after a clear yes. Works with fixed questions when there is no language model. Tried with real speech (a computer voice) in Hindi and English: the complaint was filed and the recording saved. A language model is optional and not tried. |
| `JNN-031` | Portal WebRTC Call UI (`/talk-to-neha` — Google Meet / MS Teams Style) | **Claude** | P0 | `JNN-030` | `DONE` | Sleek browser call room with live waveform, Hinglish subtitles, mic controls, and real-time auto-filling complaint card. Tried in the browser with real speech (a computer voice): the card filled itself and the complaint number was shown. |
| `JNN-032` | India PSTN Telephony Integration (Plivo / Exotel Helpline + Website Callback) | **Antigravity** | P0 | `JNN-030` | `IN_PROGRESS` | Citizens dial virtual phone number or click "Request Callback"; bridged live to Neha AI with recording stored in SeaweedFS. Call-back requests are built; staff call by hand. The telephone line to Neha is built in the format of Exotel and tested with a made-up company. Telephone calls are not recorded; that would need its own approved wording. The whole telephone call was tried on a normal computer in Exotel's format with real speech, and a test complaint was filed (`scripts/phone_call_test.py`). It found a problem, now fixed: in telephone sound "हाँ जी" is heard as one word ("हाजी"), and Neha did not take it as a yes. **Left to do:** the owner opens the Exotel account (`docs/COMPANIES.md`); then make a real call. |
| `JNN-033` | Automated Outbound Reminder Calls by Neha (To Worker & Parshad on SLA Delay) | **Antigravity** | P1 | `JNN-023`, `JNN-032` | `IN_PROGRESS` | One-way polite Hinglish reminder calls triggered by Procrastinate SLA worker; respects DND/quiet hours (8am–9pm IST). Planning, quiet hours, one call for each person and calls in the format of Exotel are built. The call always says the same words. The greeting can be made in Neha's own voice for Exotel (`python -m speech.say`, `docs/COMPANIES.md`). **Left to do:** the owner opens the Exotel account (`docs/COMPANIES.md`); then make a real call. |
| `JNN-034` | Parshad & Admin Call Recording Player + Hinglish Transcript Viewer | **Claude** | P1 | `JNN-030` | `DONE` | Embedded audio player & searchable transcript on Ticket Detail Drawer (strictly ward-isolated via pre-signed S3 URLs). A real recording is saved, and staff can play it. |

---

## Phase 5: Continuous Voice Training, OWASP Hardening & Production Launch

| Ticket ID | Title | Owner | Priority | Dependencies | Status | Acceptance Criteria |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `JNN-035` | Voice AI Dataset Curation UI (`/dev/voice-lab`) & LoRA Fine-Tuning Pipeline | **Claude** | P2 | `JNN-030` | `IN_PROGRESS` | Dev Admin reviews consent-approved Jaipur call snippets, corrects transcripts, exports training batch for STT/TTS fine-tuning. Checking, correcting, listening, download and the tool that prepares the training files and counts wrongly heard words are built. **Left to do:** the training itself. It needs recordings of real people who agreed, and a graphics card. |
| `JNN-036` | Full OWASP Top 10 Security Audit, Semgrep & Penetration Test Verification | **Claude** | P0 | All Phase 1–4 | `IN_PROGRESS` | Zero Critical/High CVEs; RLS penetration tests pass; prompt-injection tests against Neha pass; DPDP consent verified. Library checks, code scan, script codes, a login check of every address and attack tests on Neha are built. **Left to do:** a test by an outside person. |
| `JNN-037` | Performance Load Testing (150 Wards Concurrent Traffic) & Production Deployment | **Claude** | P0 | `JNN-036` | `IN_PROGRESS` | Handles 500 guest submissions at once; Neha call limit is measured first, then set; automated backups & monitoring live. 500 complaints at once pass on GitHub. HTTPS setup, monitoring and Neha's call limit setting are built and tried on GitHub. The speech programs run in Docker on GitHub too. **Left to do:** the real server and domain, and the call limit measured on that server. |