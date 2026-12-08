# JNN Database Design (v2.0)

The real design is the SQL in [database/](../database/). If this page and the SQL differ, **the SQL is right**.

| File | What it does |
| :--- | :--- |
| `database/01_schema.sql` | Creates the tables |
| `database/02_functions.sql` | Rules for filing, assigning, reminding, closing |
| `database/03_security.sql` | Who may see and do what |
| `database/04_accounts_and_guest.sql` | Login, guest photos, tracking, approval links |
| `database/05_job_queue.sql` | Job queue tables (copied from Procrastinate) |
| `database/06_alerts_and_moves.sql` | Reliable alerts and moved tickets |
| `database/07_privacy.sql` | Consent, deletion and keep-times |
| `database/08_workers.sql` | Adding, changing and removing workers |
| `database/09_city.sql` | Parshads, ward events and public numbers |
| `database/10_messages.sql` | Staff chat, surveys and daily Excel files |
| `database/11_neha.sql` | Calls with Neha and corrected transcripts |
| `database/12_reports.sql` | Daily files for workers and calls; Neha's numbers |
| `database/13_calls.sql` | Call-back requests and reminder calls |
| `database/14_office.sql` | Deadlines, working hours and holidays that an admin may change |
| `database/15_phone_and_photo.sql` | Phone calls, sound of calls, photo of the Parshad, ward map |
| `database/16_ward_covers.sql` | Cover pictures of a ward's own page, chosen by its Parshad |
| `database/17_switches.sql` | Switches a developer admin turns on and off, like Neha |
| `database/18_hearing_trial.sql` | The switch for trying a new hearing model on real calls |
| `database/19_voice_notes.sql` | Voice notes in staff chats: the sound's name and length, who may hear it |
| `database/20_voice_companies.sql` | Outside companies for Neha (Sarvam AI, Groq), test site only: encrypted keys, one company per part |
| `database/21_compare_companies.sql` | Comparing every outside company that has a key with our own models (developer admin, test site only); the activity list says only that it started |
| `database/22_test_recordings.sql` | The owner's own voice saying the 10 made-up test sentences (developer admin, test site only), for counting wrong words and comparing companies; removable |
| `database/23_test_recordings_said.sql` | What the owner actually said in each test recording (developer admin, test site only), so the comparison counts only the ears' real mistakes; recording again clears it |
| `database/tests/isolation_test.sql` | Tests, using made-up data that is removed afterwards |
| `database/tests/run.mjs` | Runs the tests without Docker |

## 1. Five ideas behind the design

1. **The database protects ward data.** The API says only *who* the user is. The database looks up their role and ward.
2. **Nobody edits a ticket directly.** The app can read tickets, but changes go through checked functions.
3. **History is kept.** Wards and Parshads have start and end dates. Ticket history and audit records cannot be edited by the app.
4. **A ticket and its alerts are saved together.** If the server stops, no alert is forgotten.
5. **Private by default.** A table with no rule shows nothing.

## 2. The tables

| Group | Tables |
| :--- | :--- |
| Places | `zones`, `delimitations`, `wards`, `localities` |
| Staff | `users`, `parshad_terms`, `worker_profiles`, `worker_skills`, `refresh_sessions`, `otp_challenges` |
| Rules | `categories`, `sla_policies`, `working_hours`, `holidays` |
| Citizens | `citizens`, `consents`, `directory_entries` |
| Complaints | `tickets`, `ticket_events`, `attachments`, `approval_requests`, `ticket_transfers` |
| Messages | `notifications`, `message_threads`, `thread_members`, `messages` |
| Public work | `ward_events`, `surveys`, `survey_responses`, `ward_goals` |
| Neha and privacy | `ai_calls`, `audit_log`, `erasure_requests`, `retention_policies` |

```mermaid
erDiagram
    DELIMITATIONS ||--o{ WARDS : defines
    ZONES ||--o{ WARDS : contains
    WARDS ||--o{ PARSHAD_TERMS : has
    USERS ||--o{ PARSHAD_TERMS : serves
    USERS ||--o| WORKER_PROFILES : may_be
    WARDS ||--o{ TICKETS : owns
    CITIZENS ||--o{ TICKETS : files
    WORKER_PROFILES ||--o{ TICKETS : repairs
    CATEGORIES ||--o{ TICKETS : describes
    TICKETS ||--o{ TICKET_EVENTS : history
    TICKETS ||--o{ ATTACHMENTS : photos
    TICKETS ||--o{ APPROVAL_REQUESTS : asks_citizen
    TICKETS ||--o{ TICKET_TRANSFERS : moves
    TICKETS ||--o{ NOTIFICATIONS : alerts
    CITIZENS ||--o{ CONSENTS : agrees
    CITIZENS ||--o{ DIRECTORY_ENTRIES : listed_in
    WARDS ||--o{ DIRECTORY_ENTRIES : holds
```

## 3. Ticket life

```mermaid
stateDiagram-v2
    [*] --> TODO: complaint filed, worker chosen
    TODO --> IN_PROGRESS: worker starts
    IN_PROGRESS --> PENDING_APPROVAL: after photo uploaded
    PENDING_APPROVAL --> CLOSED: citizen approves
    PENDING_APPROVAL --> REOPENED: citizen rejects
    PENDING_APPROVAL --> AUTO_CLOSED: no reply in 72 hours
    AUTO_CLOSED --> REOPENED: within 7 days
    REOPENED --> IN_PROGRESS: worker starts again
    TODO --> DUPLICATE: merged
    IN_PROGRESS --> DUPLICATE: merged
    REOPENED --> DUPLICATE: merged
    IN_PROGRESS --> TODO: reassigned or moved
    REOPENED --> TODO: reassigned or moved
```

A Nagar Nigam or Developer Admin can also close any open ticket. They must give a reason, and it is recorded.

"Delayed" and "escalated" are **flags, not statuses**:

- `escalation_level` 0 = normal, 1 = Parshad told, 2 = Nagar Nigam told
- `needs_worker` = no suitable worker is free

## 4. Who can see what

| Data | Admins | Parshad | Worker | Guest |
| :--- | :--- | :--- | :--- | :--- |
| Tickets | All | Own ward | Own tasks | Basic status, by ticket number |
| Citizens | All | Own ward | None | None |
| Calls | All | Own ward | None yet | None |
| Audit log | All | None | None | None |

Database accounts:

| Account | Used by | Power |
| :--- | :--- | :--- |
| `jnn_app` | Logged-in API requests | Only what the table above allows |
| `jnn_public` | Guest requests | File, track and decide through functions; read public pages; answer surveys |
| `jnn_jobs` | Background jobs | Reminders, auto-close, sending alerts |
| `jnn_owner` | Owns tables | Nobody logs in as it |
| `jnn_definer` | Owns functions, skips RLS | Nobody logs in as it |

## 5. What the API must do

```sql
BEGIN;
SELECT set_config('app.user_id', '<id from the verified login token>', true);
-- queries here
COMMIT;
```

- The last value **must be `true`**. It clears the user when the transaction ends, so the next request cannot inherit it.
- Take the user ID only from the checked login token.
- Use a separate connection pool for each account.
- Check OTP, CAPTCHA and rate limits **before** calling `submit_complaint`.
- The approval link only shows a page. Call `citizen_decide` when the citizen presses Confirm.
- Encrypt phone numbers in the API. Keep the keys outside the database.
- Guests get `LOW` or `MEDIUM` priority unless the server's own rules raise it.

## 6. Deadlines

| Type | Reminder 1 | Reminder 2 | Parshad | Nagar Nigam |
| :--- | :--- | :--- | :--- | :--- |
| Urgent, day and night | 4 h | 8 h | 12 h | 72 h after the Parshad |
| Standard | 12 working h | 24 working h | 36 working h | 72 h after the Parshad |

Reopening, moving or reassigning a ticket restarts its clock.

## 7. Test result (2 December 2026)

**60 of 60 checks passed** on PostgreSQL 19 (PGlite). We also broke the security on purpose in a copy to check the tests notice; results are in `docs/MEMORY.md`.

Not tested yet:

- The planned server version, PostgreSQL 18 with PostGIS (Docker cannot run on this PC)
- Many users at the same moment
- Speed with lots of data
- Real ward maps

## 8. Still to be built

These are closed to everyone until their ticket adds safe access:

- Login, OTP and creating staff or Parshads
- Guest photo records, AI call records and creating chat threads
- Phone lookup for sending SMS
- Linking survey answers to a citizen, with consent
- Moving open tickets if ward boundaries change again
- Turning these SQL files into Alembic migrations
