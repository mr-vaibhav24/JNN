# Project Requirements Document (PRD) — Jaipur Nagar Nigam (JNN)

> **Project Name:** Jaipur Nagar Nigam — Smart Civic Grievance & AI Voice Redressal Platform  
> **Version:** 2.0 (December 2026) | **Scope:** Phase 1 (Core Civic Platform) + Phase 2 (AI Hinglish Voice Agent "Neha" & Surveys)

---

## 1. Product Vision & Mission

Jaipur Nagar Nigam serves millions of citizens across **13 Zones and 150 Wards**. Citizens frequently face everyday civic issues—broken street lights, missed garbage collection (*safai*), overflowing drains, road potholes, or stray animal hazards—yet struggle with opaque complaint portals, slow manual routing, and zero accountability.

**Our Vision:** Build a **zero-friction, transparent, automated civic operating system** where:
1. Any citizen can report a problem in **under 30 seconds without logging in** (via Web Portal, WhatsApp, or a natural Hinglish phone call with **Neha AI**).
2. Complaints **instantly route** to the **Nagar Nigam Admin**, the exact **Ward Parshad (Corporator)**, and an **auto-assigned Field Worker**.
3. An automated **SLA & Escalation Engine** chases unfinished tasks (2 automated reminders → automatic Parshad escalation).
4. A complaint closes **when the citizen confirms**. Two exceptions: no reply for 72 hours, or an admin closes it with a recorded reason.
5. Every Parshad gets a clean **Shopify-grade Dashboard**, a **Jira-style Scrum Board**, a **strictly ward-isolated Citizen Directory**, and a **Public Achievements & Events Showcase**.

---

## 2. User Roles & Permissions Matrix (RBAC + Ward RLS)

| Capability | Developer Admin | Nagar Nigam Admin | Parshad Admin (Ward) | Field Worker | Citizen (Guest) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Dev Portal (`/dev`: Roadmap, Tickets, Design Guide, API)** | Full Access | No | No | No | No |
| **Manage Zones (13) & Wards (150)** | Full | Full | Read Own Ward | Read Own Ward | Public Map View |
| **Add / Manage / Assign Parshads** | Full | Full | Edit Own Profile Only | No | View Public Profile |
| **Impersonate / Inspect Any Parshad Dashboard** | Full | Full | Own Dashboard Only | No | No |
| **Add / Manage Field Workers** | All Wards | All Wards | Own Ward Only | Own Profile Only | No |
| **View & Manage Complaints (Tickets)** | All 150 Wards | All 150 Wards | **Own Ward ONLY** | **Assigned Tasks ONLY** | **Own Ticket Only (ID/OTP)** |
| **Kanban + List Dual View** | Full | Full | Own Ward Only | My Tasks Board | Status Timeline |
| **Citizen Directory Access** | All 150 Wards | All 150 Wards | **Own Ward ONLY** | Masked Phone (Call Proxy) | No |
| **Events & Public Achievements Manager** | All Wards | Approve / Feature | Own Ward CRUD | No | Public View |
| **Direct Communication Channel** | All Channels | Parshads & Workers | Own Workers & Nigam | Own Parshad | SMS / WhatsApp / Neha AI |
| **Listen to AI Call Recordings & Transcripts** | All Calls | All Calls | Own Ward Calls Only | Assigned Ticket Clips | Own Call Summary |
| **Launch & Analyze Citizen Surveys** | All Wards | City / Zone / Ward | Own Ward Only | No | Submit as Guest |
| **Approve Ticket Closure & Rate Work** | Override (Audit) | Override (Audit) | Cannot Self-Close | Request Closure | **Primary Approver** |

---

## 3. Core User Journeys & Functional Requirements

### 3.1 Public Portal & Guest Citizen Journey (Zero-Login)
1. **Interactive Homepage:**
   - Clean civic hero with instant **"File a Complaint in 30 Seconds"** CTA, **"Track Your Complaint"** bar, **"Talk to Neha AI"** button (Phase 2), and live city-wide transparency counters (Total Resolved, Avg Resolution Time, Top Performing Wards).
   - Interactive **Jaipur 150-Ward Map** where citizens can click their area to view their **Ward Parshad's Profile, Recent Events/Achievements (with photos), and Ward Performance Score**.
2. **Guest Complaint Filing (No Login Required):**
   - Required fields (aligned with standard *Jan Sevak* ward intake):
     - Citizen Full Name
     - Mobile Number (10-digit Indian format; optional quick OTP verification to prevent spam)
     - Ward Number (1–150) **with Auto-Detect via GPS Pin or Colony/Mohalla search**
     - Area / Colony / Mohalla & Complete Street Address + Landmark
     - Complaint Category (e.g., Street Light, Sanitation/Safai, Sewer/Drainage, Road Repair, Garbage Van, Parks, Encroachment)
     - Sub-Category 1 (e.g., *Pole Light Not Working*, *New Light Required*, *Wire Fault*)
     - Sub-Category 2 (e.g., *Single Pole*, *Entire Lane Dark*, *Sparking/Hazardous*)
     - Description (text or voice note) + Up to 3 Photos (auto-compressed + EXIF GPS extracted)
     - Consent checkbox to join the Ward Citizen Directory for civic updates.
3. **Instant Dual-Copy Distribution & Auto-Assignment:**
   - Ticket created (e.g., `JNN-0012130`).
   - **Copy 1** visible on **Nagar Nigam Admin** city-wide dashboard.
   - **Copy 2** routed exclusively to **Ward 72 Parshad** dashboard.
   - **Auto-Assignment Engine** selects the matching active **Field Worker** for `(Ward 72 + Category: Street Light)` using least-open-load round-robin balancing.
   - Citizen immediately receives **SMS + WhatsApp** confirmation with Ticket Number and direct tracking link.
4. **Citizen Approval & Closure Loop:**
   - When the Field Worker completes the repair and uploads a geo-tagged **"After" photo**, ticket moves to `PENDING_APPROVAL`.
   - Citizen receives an automated **SMS + WhatsApp message** with the proof photo and a link. The link opens a page with two buttons (opening the link alone decides nothing, because message apps may open links by themselves):
     - **"Haan, Kaam Ho Gaya (Approve & Close)"** → prompts 1–5 star rating + brief feedback → Ticket moves to `CLOSED`.
     - **"Nahi, Samasya Abhi Bhi Hai (Reopen)"** → prompts reason → Ticket moves to `REOPENED` and alerts the Parshad immediately!
   - *Safeguard:* If citizen does not respond within 72 hours (after 1 reminder), ticket auto-closes as `AUTO_CLOSED` (still reopenable within 7 days).

### 3.2 Parshad (Corporator) Dashboard (Shopify-Inspired UI)
- **KPI Overview Strip:** Total Ward Queries, Completed, In Progress, Pending Citizen Approval, Delayed / SLA Breached.
- **Dual Complaint Views:**
  1. **Index List / Card View:** Filter by status, category, worker, date range, SLA status; bulk actions; CSV/PDF export.
  2. **Jira-Style Scrum / Kanban Board:** Drag-and-drop columns. A drag only does what that person may do; **nobody can drag a ticket to `CLOSED`**:
     - `TODO` (Worker chosen, not started; also holds `REOPENED`)
     - `IN_PROGRESS` (Worker has started)
     - `PENDING_APPROVAL` (Awaiting Citizen Confirmation)
     - `CLOSED` (Also holds `AUTO_CLOSED`, shown with its own badge)
     - *(Visual highlight badges for `DELAYED` and `ESCALATED` tickets)*
- **Worker Team Management:** Add/edit/deactivate ward workers, assign skill tags (Electrical, Safai, Plumbing, Road), view per-worker completion rate & average resolution time.
- **Public Profile & Events Manager:** Post ward work updates, inauguration events, cleanliness drives with photo galleries and timestamps; automatically published to the public `/ward/[wardNo]` page.
- **Ward Citizen Directory (Strict Ward Isolation):** Searchable CRM of all residents in that Parshad's ward collected via complaints & surveys (`Name, Mobile, Ward No., Colony, Address, Total Complaints, Last Contacted`). Cannot view or export any other ward.
- **Communication Center:**
  - Dedicated chat/notice thread with Nagar Nigam Admin.
  - Direct task chat & voice notes with Ward Workers.
  - Phase 2: Embedded audio player & Hinglish transcript viewer for all "Neha AI" calls linked to their ward.

### 3.3 Nagar Nigam Admin Panel
- **City-Wide Command Center:** Heatmap across 13 Zones & 150 Wards, SLA compliance leaderboard, top unresolved categories.
- **Parshad & Ward Management:** Create/edit 150 Wards, assign/replace Parshads, set monthly resolution goals/targets per ward.
- **Parshad Drill-Down Mode:** Click any of the 150 Parshads to open their dedicated profile & live dashboard (tickets, workers, SLA delays, ward directory).
- **City-Wide Citizen Directory & Survey Builder:**
  - Create custom surveys (e.g., *Door-to-Door Waste Collection Satisfaction*, *Monsoon Drainage Audit*) shareable via public short link, SMS, or WhatsApp.
  - Auto-appends consenting respondents to the Citizen Directory for targeted ward broadcasts.
- **Direct Channel:** Broadcast notices to all 150 Parshads or message an individual Parshad/Worker directly.

### 3.4 Developer Admin & Built-In Development Page (`/dev`)
Accessible strictly to `DEVELOPER_ADMIN` role:
- **Interactive Project Roadmap & Kanban Board:** Live view of all Project Phases (Phase 0 to Phase 5) and Tickets (`JNN-001`..`JNN-045`) synced with `docs/ROADMAP.md`, showing assignee (`Claude` vs `Google Antigravity`), status, PR link, and QC sign-off.
- **Living Design System Guide:** Interactive component showcase of our Shopify Polaris-inspired tokens, buttons, badges, modals, tables, and animation guidelines.
- **System & AI Ops Panel:** API Swagger link, PostgreSQL RLS health check, job queue size, OmniRoute LLM spend/savings monitor, and Phase 2 Voice AI dataset curation console.

---

## 4. Automated SLA & Escalation Rules

| Event | Trigger Timing (Configurable per Category) | Automated Action |
| :--- | :--- | :--- |
| **Auto-Assign** | `T + 0 min` (On ticket creation) | Assign to least-loaded active Worker matching `(ward_id, category)`. Send WhatsApp/SMS task card. |
| **Reminder #1** | `T + 4 hrs` (Urgent) / `T + 12 hrs` (Standard) if the work is not finished | Send WhatsApp/SMS reminder to Worker (+ Phase 2 Neha AI outbound reminder call). |
| **Reminder #2** | `T + 8 hrs` (Urgent) / `T + 24 hrs` (Standard) if the work is not finished | Send urgent Reminder #2 to Worker (marked high priority). |
| **Parshad Escalation** | After **2 unanswered reminders** (`T + 12 hrs` / `T + 36 hrs`) | Set `escalation_level = 1`; send high-priority dashboard alert + SMS/WhatsApp (+ Neha reminder call) to Ward Parshad to **reassign worker**. |
| **Nagar Nigam Escalation** | `T + 72 hrs` unresolved after Parshad alert | Flag ticket on Nagar Nigam Admin Command Center (`escalation_level = 2`). |

---

**Clock rules:** urgent deadlines run day and night. Standard deadlines count working hours only (India time, no holidays). Reopening, moving or reassigning restarts the clock.

### 4.1 Special cases
| Case | What happens |
| :--- | :--- |
| Wrong ward | Parshad asks for a move; Nagar Nigam decides. The ticket number stays the same. |
| Same problem reported twice | Parshad or admin merges tickets in the same ward and category. The citizen is told. |
| No worker free | Ticket stays in `TODO` with a "needs worker" flag, and the Parshad is told at once. |
| Submit pressed twice | Only one ticket is made. |

### 4.2 Privacy
- Filing a complaint never forces anyone into the directory. That needs its own tick box.
- Call recording and AI training need **separate** consent.
- Anyone with a ticket number sees only its status, ward and dates. More details need an OTP.
- Citizens can withdraw consent or ask for deletion. Keep-times for data must be approved before launch.
- A live site may use the Nagar Nigam name only with its written permission.

## 5. Phase 2: "Neha" — Natural Hinglish Voice AI Agent

### 5.1 Conversational Persona & Script Behavior
- **Name & Identity:** **Neha**, Jaipur Nagar Nigam AI Civic Assistant.
- **Language:** Natural, warm **Hinglish** (core Hindi with everyday English civic words like *road light, complaint, ward number, portal, address*), tuned to understand Rajasthani/Jaipur accents, Hindi numerals (*"bahetar"* → `72`, *"ek sau chaubis"* → `124`), and local Jaipur geography (*KGB ka Rasta, Johari Bazar, Tonk Road, Vaishali Nagar, Mansarovar*).
- **Sample End-to-End Call Flow:**
  1. **Neha:** *"Hello sir/ma'am, main Neha bol rahi hoon Jaipur Nagar Nigam se. Main kis prakar aapki sahayata kar sakti hoon?"*
  2. **Citizen:** *"Mera ghar ke aage road light nahi chal rahi, 3 din se kharab ho gayi hai."*
  3. **Neha:** *"Accha, main samajh gayi. Kya aap apna naam aur proper address bata sakte hain jahan ye light kharab hai?"*
  4. **Citizen:** *"Mera naam Ramesh hai, main KGB ka Rasta, Johari Bazar mein rehta hoon."*
  5. **Neha:** *"Dhanyavaad Ramesh ji. Kya aapko apna Ward Number pata hai?"*
  6. **Citizen:** *"Ward number bahetar (72)."* *(If citizen says "pata nahi", Neha auto-looks up Johari Bazar ward via tool call and confirms!)*
  7. **Neha:** *"Accha ji, maine aapki Road Light ki complaint Ward 72 ke liye note kar li hai. Aapka complaint number hai **12130**. Aapko SMS aur WhatsApp par details bhej di gayi hain, aur aap portal par bhi track kar sakte hain. Jald hi hamari team aapki samasya ka samadhan karegi. Thank you!"*
- **Automated Post-Call Actions:**
  - Creates structured Ticket in DB + auto-syncs to downloadable **Workbook Sheet (Excel/CSV/Google Sheets webhook)** with: `Name, Mobile, Ward No., Address, Call Recording URL, Hinglish Transcript, Category, Sub-Category, Related Parshad, Auto-Assigned Worker`.
  - Dispatches SMS/WhatsApp ticket confirmation to citizen.

### 5.2 Dual Calling Interfaces
1. **Portal Web Call (Google Meet / MS Teams Style):** Citizens click *"Talk to Neha"* on the homepage → browser WebRTC room opens with live audio visualizer, mute/end controls, real-time Hinglish caption stream, and live auto-filling complaint summary card on the right side!
2. **Standard Phone Helpline & Callback (PSTN):** Citizens dial a dedicated Jaipur Nagar Nigam virtual helpline number OR request an instant callback on the website → Cloud Telephony (Plivo/Exotel) bridges the regular phone call to Neha AI.

### 5.3 Outbound One-Way Reminder Calls (Worker & Parshad)
- Triggered automatically by the SLA Engine (no complex conversation required — crisp informative delivery + optional DTMF `Press 1 to acknowledge`):
  - **To Worker:** *"Namaste, main Jaipur Nagar Nigam se Neha bol rahi hoon. Aapke area mein Ramesh ji ne road light ke liye complaint number 12130 dali hai, KGB ka Rasta, Ward 72. Kripya is complaint ko jaldi se jaldi complete karein. Dhanyavaad."*
  - **To Parshad (on Escalation):** *"Namaste Parshad ji, main Jaipur Nagar Nigam se Neha bol rahi hoon. Ward 72 mein Ramesh ji ki road light complaint 12130 par do reminder ke baad bhi kaam pending hai. Kripya apne dashboard par jakar isse doosre worker ko reassign karein."*

### 5.4 Continuous Open-Source Model Self-Training Flywheel
- All call recordings (with caller consent notice at call start) are stored in encrypted SeaweedFS storage.
- Developer Admins can review flagged low-confidence Hinglish transcripts in `/dev/voice-lab`, correct local Jaipur terms/accents, and export clean HuggingFace JSONL/audio datasets for periodic LoRA fine-tuning of our open-source STT (`IndicConformer`/`Whisper`) and TTS (Indic-Speak or IndicF5, once licences are cleared) models.