# Project Memory, Status Tracker & Minutes of Meeting (MoM)

> **Purpose:** Persistent institutional memory for humans and AI agents (`Claude` & `Google Antigravity`). Always read this file at the start of every session and append decisions/progress before ending.

---

## 1. Current Project Snapshot

- **Project Name:** Jaipur Nagar Nigam (JNN) — Civic Grievance & AI Voice Redressal Platform
- **Current Stage:** everything that can be built without the owner is built; the one-ward pilot waits for the owner
- **Active Goal (`/goal`):** the owner's list in `docs/OWNER.md`
- **Completion Progress:** `57 / 68 tickets` done, 2 ready for checking, 9 in progress, 0 not started. `JNN-003` was dropped and is not counted. The list is in `ROADMAP.md`; do not repeat it here.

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
| Dec 2026 | `ADR-013` | A fifth limited account, `jnn_auth`, for login only. Updates ADR-008. | Other accounts can never read password hashes or codes. |
| Dec 2026 | `ADR-014` | Claude takes over backend tickets `JNN-002` to `006`, `009`, `011`, `012`, `017`, `023` and `045`. | Project Owner's decision. |
| Dec 2026 | `ADR-015` | Speech with **Faster-Whisper and Kokoro** on our own computer; MSG91, Meta and Exotel as companies. Updates ADR-005. | Free licences, no login needed, and no citizen's voice leaves our server. |
| Dec 2026 | `ADR-016` | **Pink City look** for the whole website; complaint form in four steps. Updates ADR-002. | Project Owner's decision: elegant, easy, and clearly from Jaipur. |
| Dec 2026 | `ADR-017` | **No OmniRoute and no Google Sheets.** Updates ADR-006. | Project Owner's decision: not needed, and no data goes to Google. |

---

## 3. Open Questions & Pending User Inputs

1. **Google Form Reference (`https://tinyurl.com/JanSevakWard44`):**
   - *Status:* Pending manual paste (checked 2 Dec 2026: the form needs sign-in, error 401).
   - *Action Needed:* Paste the exact form questions/options here so Claude can verify 100% alignment with `JNN-011` and `JNN-013` (Complaint Categories, Sub-Categories, and Citizen Directory fields).
2. **Accounts:** MSG91, Meta and Exotel were chosen on 3 December 2026. The owner opens the accounts (`docs/COMPANIES.md`).
3. **Official ward file, zones, Parshads and permission:** needed before the pilot. 13 zones is not confirmed. Guide: `docs/WARDS.md`; draft letter: `docs/OWNER.md`.
4. **Permission sentences:** approved by the owner on 8 December 2026, saved as `v1` (`docs/OWNER.md`, section 4).
5. **Docker on this PC:** virtualization is off and WSL is missing. Real tests run on GitHub instead. Another PostgreSQL already uses port 5432 on this PC.
6. **Server, domain and backup place:** not chosen. Also: who keeps the private backup key?
7. **Keep-times:** chosen (3 years and 1 year). An admin must press Save on "Data keeping".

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

### MoM #005 — Ten more tickets (2 Dec 2026)
- **Decision:** Project Owner asked Claude to take over `JNN-002`, `004`, `005`, then the next 10 tickets by priority.
- **Done:** Docker services, migrations, limited database accounts, test data, login, complaint API, worker choice, reminders, many-users tests.
- **Ready for checking:** pages for complaint, tracking, worker and citizen approval (`JNN-013` to `016`).
- **Tested on GitHub:** PostgreSQL 18, 60 isolation checks, 46 server tests, and one complaint with a photo through the real server and SeaweedFS.
- **Not tested:** pages with the real server in a browser; a real phone; real SMS (`JNN-024`).
- **Placeholders, not official:** wards, borders, categories, deadlines, working hours, consent wording approved as `v1` (8 December 2026) but not yet read by the Nigam.
- **Known limit:** the script security rule still allows inline scripts. Checked in `JNN-036`.

### MoM #006 — Moves, duplicates and reliable alerts (2 Dec 2026)
- **JNN-042:** done. An alert may arrive twice in rare cases, but is never lost. After 12 failed tries it is marked for a person.
- **Problem fixed:** a killed reminder program could have blocked later reminders. Jobs no longer use locks; the database locks each row.
- **Tested on GitHub:** the program was killed before a real deadline and started again. All four alerts went out once.
- **JNN-039:** API tested on PostgreSQL 18. The `/staff` page was tried only with a stand-in server.
- **Not tested:** real SMS or WhatsApp (`JNN-024`).

### MoM #007 — Privacy and backups (2 Dec 2026)
- **Decision:** Project Owner asked Claude to do `JNN-040` and `JNN-043`.
- **JNN-043:** done. On GitHub, all data was destroyed and restored. Every row, rule and file was the same.
- **Deleted people stay deleted:** restoring an older backup deletes them again.
- **JNN-040:** server tested. The `/privacy` page was tried only with a stand-in server.
- **Rules:** deletion waits for open complaints, unless the citizen cancels them. It also waits if other people's complaints are joined to it. The ticket number, ward, category, status and dates stay.
- **Known limits:** an admin's written closing reason in the audit log, and staff chat, are not cleared. (Complaint chat is cleared since MoM #009.) A photo whose complaint failed to save stays in storage. If the server and its storage are both lost, a deletion made after the last backup must be asked for again.
- **Not decided:** keep-times, consent wording, and the second place for backups.

### MoM #008 — Staff area, city page and security check (3 Dec 2026)
- **Decision:** Project Owner asked Claude to choose and do the next 10 tickets: `017`, `018`, `020`, `022`, `027`, `036`, `021`, `008`, `010`, `019`.
- **JNN-017:** done; tested on PostgreSQL 18.
- **Built:** complaint list and board, workers, contact list, opening one ward (recorded), Excel and CSV, city page, goals, changing a Parshad, ward events, public ward page, homepage, developer health page.
- **Rules:** a removed Parshad or worker loses access at once. Nobody can drag a complaint to Closed. Only event photos can become public, never complaint photos.
- **Security:** a scan found known holes in the photo library Pillow 12; it is now version 13. Scripts on a page need a one-time code; this replaces the known limit in MoM #005.
- **Tried only with a stand-in server:** all new pages. A test attack in the browser was blocked.
- **Not built:** ward map and Parshad photo, scheduled exports, Google Sheets, Neha security tests, an outside security test.
- **Known limit:** an event photo whose record failed to save stays in storage.

### MoM #009 — Chat, surveys, messages to phones, and Neha (3 Dec 2026)
- **Decision:** Project Owner asked Claude to choose 10 more tickets: `024`, `025`, `026`, `027`, `037`, `028`, `030`, `031`, `034`, `035`.
- **Real browser tests:** all staff and citizen pages now run on GitHub with the real server. This closed `018` to `022` and `039`.
- **JNN-025, 026:** done. The live chat line carries only ids, never words. Survey results show counts, never who answered.
- **JNN-037:** 500 complaints at once: none lost, no number used twice.
- **Neha's rules:** three tools only. Our code, not the language model, reads the complaint back and saves it only after a clear yes. The words of a call are kept only with consent, and only if a complaint was filed, so they can be deleted later.
- **Neha works without a language model:** fixed questions, in Hindi and English. A model server can be added in `.env`; callers' words must never go to a free public service.
- **Blockers:** SMS and WhatsApp companies (`024`); speech models and a GPU (`029`); phone company (`032`).
- **Known limits:** names that a caller says stay in training texts until a developer removes them. Long numbers are hidden, but numbers spoken as words are not.

### MoM #010 — Real speech, ward map and final checks (3 Dec 2026)
- **Decision:** Project Owner asked Claude to finish all tickets without stopping, and not to wait for Docker or GitHub.
- **Choices by the owner:** MSG91 and Meta for messages, Exotel for calls, server later, keep-times of 3 years and 1 year. Google Sheets (`027`) and OmniRoute (`003`) stay open.
- **Built:** hearing and speaking on our own computer (Faster-Whisper, Kokoro), sound recordings, the telephone line for Exotel, the ward map, the tool for the official ward file, the Parshad's photo, reports, time limits, holidays, data keeping, and one look for all pages.
- **Tried with real speech:** a computer voice called Neha in the real page, in Hindi. The complaint was filed and the recording saved. By a program, the same in English.
- **Found and fixed:** the first letter of a sentence was cut; a repeated sentence made Neha too slow; "seventy-two" was taken for a place; the permission sentence did not say that the sound is saved; the map button did not work on iPhones; wrong mobile numbers were refused only after the photos were sent.
- **Not tested:** a real phone, real people's voices, a real message or call, a real server, a test by an outside security person.
- **Known limit:** Neha answers after 3 to 5 seconds on a normal computer. One second needs a graphics card.

### MoM #011 — Pink City look (4 Dec 2026)
- **Decision:** Project Owner asked for an elegant website with the best user experience, and for better drop-down menus and scrollbars everywhere.
- **Choices by the owner:** Pink City look; complaint form step by step; close Google Sheets (`027`); drop OmniRoute (`003`); the free font Rozha One may be used.
- **JNN-052:** done. Every page has the new look, in English and Hindi, light and dark. The rules are in `DESIGN.md`.
- **New:** a palace on the home page whose lit windows show solved complaints; four short steps for a complaint; a question box before anything that cannot be undone; cards instead of tables on phones and tablets; drop-down lists and scrollbars in our colours.
- **Language and look** are now kept in two small cookies. A page opens at once in Hindi or in dark, without a flash of the other one.
- **New tests:** words must be easy to read in light and dark; the four steps keep everything that was typed; "no" in the question box changes nothing.
- **Tried with a stand-in server:** all pages on phone, tablet and computer. The page tests with the real server run on GitHub.
- **Not tested:** a real phone (`051`), very old browsers, a person who uses a screen reader.

### MoM #012 — Better hearing for Hindi and English (6 Dec 2026)
- **Decision:** Project Owner asked for a plan to make Neha hear mixed Hindi and English much better, and to learn from real calls. The owner then asked for tickets.
- **New tickets:** `053` two listeners and a place-name list; `054` confidence score and reading back; `055` check list in the voice lab; `056` fixed test sounds and a release gate; `057` training from corrected calls and a mistake fixer.
- **Rules kept:** only calls with consent are used; personal details are removed first; nothing goes to a free public service; Neha still has only three tools and saves only after a clear yes.
- **Needs from the owner:** real callers who agree to be recorded, and a graphics card for training.

### MoM #013 — Official categories and one box before a call (6 Dec 2026)
- **Decision:** Project Owner asked to use the complaint categories of the Nagar Nigam portal, so complaints can later go to the portal, and for Neha to ask about the exact problem.
- **Built (`JNN-058`):** 34 categories and 181 sub-categories with the portal's own numbers (`docs/CATEGORIES.md`). Neha understands the caller's words and asks one short question when only the kind is clear ("safai karwani hai").
- **Decision:** the call page shows one box only: "I agree to the call policy". All points are on the page `/talk-to-neha/policy`.
- **What the box covers:** the details are used for the complaint, and the sound and words of the call are kept with it, so staff can check the call. **Training Neha is off for web calls:** under the DPDP law that needs its own, separate yes, and a separate box was not wanted. So web calls do not feed the voice training (`JNN-055`, `JNN-057`) until the owner decides otherwise.
- **Decision (same day):** every ward has its own page and short link, like `/W144`, which the Parshad can share. A complaint started there already has the ward. The Parshad manages the page (photo, words, events, up to 4 top pictures) in the own panel (`JNN-059`). New database file `16_ward_covers.sql`.
