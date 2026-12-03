# Jaipur Nagar Nigam (JNN) — Deep Research & Comparative Analysis

> **Status:** v2.0 | **Last Updated:** December 2026 | **Location Context:** Jaipur, Rajasthan, India

---

## 0. December 2026 Corrections

These win over anything older below.

| Topic | Finding | Our choice |
| :--- | :--- | :--- |
| Next.js 15 | Support has ended, or [ends Jan 2027 by one report](https://www.itechtics.com/eol/nextjs) | Next.js 16 |
| MinIO | [Archived](https://github.com/minio/minio) | [SeaweedFS](https://github.com/seaweedfs/seaweedfs), Apache-2.0 |
| DIGIT `URBAN` | [Archived](https://github.com/egovernments/URBAN), MIT | Study its ideas only |
| IndicF5 | [MIT tag, sign-in needed; page recommends Indic-Speak](https://huggingface.co/ai4bharat/IndicF5) | Compare both; check licences |
| `hinglish-tts` | [Mixed licence](https://github.com/harrrshall/hinglish-tts) | Do not use until cleared |
| Background jobs | [Procrastinate](https://github.com/procrastinate-org/procrastinate) stores jobs in PostgreSQL; seeks maintainers | Use it behind a small adapter, so it can be swapped |
| PostgreSQL | [PostgreSQL 18 + PostGIS 3.6 image](https://github.com/postgis/docker-postgis) exists | Use it |
| Privacy law | [Main duties start around May 2027](https://www.barandbench.com/view-point/meity-notifies-final-digital-personal-data-protection-rules-2025) | Build privacy in now; get legal advice |
| Wards | [150 wards, September 2026 election](https://beautifuljaipur.com/rajasthan-nikay-chunav-2026-jaipur-to-vote-on-september-11-reservation-of-150-wards-finalised/) | Official lists only; results in news conflict |
| Zones | **13 zones not confirmed** | Ask the Nagar Nigam |
| Ward map | [OpenCity KML is for 2024 Greater Jaipur](https://data.opencity.in/dataset/jaipur-municipal-corporation-wards-map) | Do not use it to route complaints |

## 1. Ground-Truth Civic Context: Jaipur Nagar Nigam (2025–2026 Restructuring)

Understanding the real administrative geometry of Jaipur is critical so our database schema, ward maps, and routing rules match reality on Day 1:

- **Single Unified Corporation:** On **10 November 2025**, the Government of Rajasthan merged the previously split *Jaipur Greater* (150 wards) and *Jaipur Heritage* (100 wards) corporations back into **one unified Jaipur Municipal Corporation (Nagar Nigam Jaipur)**.
- **Administrative Hierarchy:**
  - **1 Municipal Corporation** (`Jaipur Nagar Nigam`)
  - **13 Administrative Zones (not confirmed)** (often referred to informally as Blocks/Zones)
  - **150 Delimited Wards** (down from 250; many ward numbers and boundaries changed during the 2025–2026 delimitation)
  - **150 Elected Parshads (Corporators)** — 1 per ward, directly accountable to residents
  - **Ward-Level Field Workers** — Sanitation (Safai), Street Lights (Electrical), Drainage/Sewer, Roads, Stray Animals, and Horticulture teams
- **Critical UX Insight Discovered via Research:** Because ward boundaries changed from 250 to 150 wards in 2025–2026, **a large percentage of Jaipur citizens do not know their new Ward Number**.
  - **Innovation:** Our portal and AI Voice Agent ("Neha") must support **Auto-Ward Detection** via:
    1. GPS Pin / Interactive Jaipur GIS Map (PostGIS point-in-polygon lookup)
    2. Locality/Mohalla/Colony fuzzy search (e.g., *"KGB ka Rasta, Johari Bazar"* → auto-resolves Ward & Zone)
    3. Manual Ward Number selection (1–150) as fallback

> **Note on Reference Form (`https://tinyurl.com/JanSevakWard44`):** Automated web indexing could not directly read behind the shortened Google Form URL. A standard Ward-level *Jan Sevak* intake schema (Citizen Name, Mobile, Ward No., Mohalla/Colony, Full Address, Category, Sub-Category 1 & 2, Photo Proof, Survey Consent) has been modeled in `PRD.md`. Once you paste the exact form fields into `docs/MEMORY.md`, Agent Claude will align the schema 1:1.

---

## 2. Comparative Analysis: Existing Civic Grievance Platforms

We benchmarked **6 leading civic-tech systems** (Indian & global) to identify gaps that Jaipur Nagar Nigam can leapfrog:

| Platform | Scope | Guest Filing? | Ward/Parshad Isolation | Kanban/SLA Automation | Citizen Closure Approval | Voice AI (Hinglish) | Key Weaknesses We Solve |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Rajasthan Sampark (181)** | State-wide (All Rajasthan Depts) | Partial (OTP/SSO) | Dept-level, not Parshad-centric | Basic 30-day appeal | Partial (Call center check) | Human call center + basic web bot | Slow multi-dept routing; not tailored to Parshad ↔ Ward Worker micro-management |
| **JMC Samadhan (`jaipurmc.org`)** | Jaipur Municipal | Form-based | Zone/Officer centric | Limited visibility | Weak feedback loop | Human call centre (`0141-2747400`, 8am–10pm) | Outdated UI, no 24x7 AI voice, no Parshad public achievement showcase or Kanban board |
| **Swachhata MoHUA** | National Sanitation | App login required | ULB sanitary inspector | Photo-based | Citizen upvote/rating | None | Sanitation-only; forces app download; no streetlight/road/general ward CRM |
| **eGov DIGIT (PGR)** | Open-source Urban OS | Configurable | Role-based | Strong rule engine | Yes | None built-in | Heavy enterprise Java/Spring footprint; complex for rapid Parshad-first adoption |
| **FixMyStreet (mySociety)** | UK/Global Open Source | Yes | Council ward mapping | Map-first reporting | Public status updates | None | Western UX; lacks Indian WhatsApp-first & Hinglish voice workflows |
| **JNN Platform (Ours)** | **Jaipur 150 Wards** | **100% Zero-Login Guest** | **Strict Ward RLS (Parshad-only scope)** | **Jira Kanban + Auto-Assign + 2-Reminder Escalation** | **Mandatory SMS/WhatsApp Citizen Approval** | **24x7 "Neha" Hinglish AI (WebRTC + PSTN)** | **Purpose-built for Indian civic ground reality + modern Shopify-grade admin UX** |

---

## 3. Recommended Technology Stack & Justification

### 3.1 Frontend Stack
- **Framework:** **Next.js 16 (App Router) + React 19 + TypeScript 5.x**
  - *Why:* SEO-friendly interactive public homepage & public Parshad microsites (`/ward/72`), server-side security boundaries, blazing-fast dashboards, and seamless integration with Tailwind CSS.
- **Design System:** **Tailwind CSS v4 + shadcn/ui (Radix Primitives) customized with Shopify Polaris Design Tokens**
  - *Why:* Gives the crisp, high-trust, ultra-clean **Shopify Admin** feel (slate/charcoal sidebar, `#F1F1F1` canvas, `#FFFFFF` elevated cards, subtle `1px` borders, pill status badges, clean index tables) without being locked into Shopify's proprietary React runtime.
- **Data & Interaction Libraries:**
  - `@tanstack/react-table` (Polaris-style filterable Index Tables for Tickets & Citizen Directory)
  - `@tanstack/react-query` (optimistic UI updates, live polling/WebSocket cache)
  - `@dnd-kit/core` & `@dnd-kit/sortable` (smooth Jira-like Scrum/Kanban drag-and-drop board)
  - `MapLibre GL JS` / `Leaflet` + Jaipur GeoJSON (interactive 150-ward map & pin picker)
  - `next-intl` (bilingual English + Hindi + Hinglish toggle)
  - `motion` (Framer Motion — guided by `emil-design-eng` & `improve-animations` skills)

### 3.2 Backend & Data Stack
- **Core API Framework:** **FastAPI (Python 3.12+) + SQLAlchemy 2.0 (Async) + Pydantic v2 + Alembic**
  - *Why:* Unifies the entire backend and Phase 2 AI/Voice stack in Python (zero language barrier between core ticketing API, SLA automation, and PyTorch/Pipecat Voice AI). Native OpenAPI/Swagger generation for the Developer Portal, rock-solid async performance, and ideal for Google Antigravity's logic/backend workflow.
- **Primary Database:** **PostgreSQL 18 + PostGIS**
  - *Why:* PostGIS enables instant GPS-to-Ward polygon lookup across all 150 wards; PostgreSQL **Row-Level Security (RLS)** blocks a Parshad from other wards, as long as the API sets the correct user.
- **Cache, Queues & Real-Time:** **Redis 7 + Procrastinate**
  - *Why:* Powers SLA countdown timers, automated 2-step worker reminders, Parshad escalation triggers, rate limiting, and WebSocket pub/sub for internal Nagar Nigam ↔ Parshad ↔ Worker messaging.
- **Object Storage:** **SeaweedFS (S3-Compatible, Self-Hosted in Docker)**
  - *Why:* Stores complaint photos, worker Before/After proofs, Parshad event galleries, and Phase 2 "Neha" call audio recordings locally with full Indian data sovereignty (DPDP Act 2023).

### 3.3 Phase 2 Open-Source Hinglish Voice AI Stack ("Neha")
To achieve ultra-natural, low-latency (`< 800ms` end-to-end turn latency) Hindi/Hinglish voice conversations with continuous self-training:

| Layer | Primary Open-Source Choice | Fallback / Hybrid Cloud Option | Notes & License |
| :--- | :--- | :--- | :--- |
| **Voice Orchestrator** | **Pipecat** (`pipecat-ai/pipecat`) or **LiveKit Agents** (`livekit/agents`) | — | Supports both WebRTC (Google Meet-style portal call) and Telephony WebSockets/SIP |
| **VAD (Turn Detection)** | **Silero VAD** + Smart Turn Detection | — | Prevents interrupting citizens mid-sentence |
| **STT (Hinglish ASR)** | **AI4Bharat IndicConformer** (`AI4Bharat/IndicConformerASR`) or **Faster-Whisper Large-v3-Turbo** | Deepgram Nova-3 / Sarvam Saarika | Fine-tunable on Jaipur street names (*Johari Bazar, Mansarovar, Malviya Nagar, Bapu Nagar*) & Hindi numerals (*bahetar* = 72) |
| **Conversational LLM** | **Qwen 2.5 14B/32B** or **Llama 3.3 70B** (via Groq / vLLM / OmniRoute) | Gemini 2.5 Flash / Claude Sonnet | Strict JSON tool-calling for live ticket creation & ward lookup |
| **TTS (Natural Hinglish)** | **Indic-Speak** or **AI4Bharat IndicF5** (test both) | Sarvam Bulbul v2 / Cartesia | Open-source Hinglish code-mixed TTS; supports voice cloning & LoRA fine-tuning from recorded audio |
| **India Telephony (PSTN)** | **Plivo** or **Exotel** (Indian DID / Virtual Number + SIP Trunking) | Twilio / Ozonetel / Vobiz | Native bidirectional WebSocket audio streaming into Pipecat/LiveKit for inbound helpline + outbound reminder calls |
| **SMS & WhatsApp** | **Meta WhatsApp Cloud API** (Official) + **MSG91 / Fast2SMS** (DLT-compliant India SMS) | Gupshup / Interakt | Mandatory DLT registration in India for citizen OTP, ticket ID, and closure approval links |

**Chosen and measured on 3 December 2026 (`JNN-029`).** Everything runs on our own computer.

| Part | Choice | Licence |
| :--- | :--- | :--- |
| Hearing | Whisper large-v3-turbo with faster-whisper | MIT |
| Speaking | Kokoro 82M, voices `hf_alpha` (Hindi) and `af_heart` (English) | Apache 2.0 |
| Knowing voices from noise | Silero v6 | MIT |
| Pronunciation | espeak-ng and phonemizer | GPLv3. Used only inside `apps/speech` on our own server. Giving that program to others would need the GPLv3 rules |
| Heading letters (4 December 2026) | Rozha One, from `@fontsource/rozha-one` | OFL 1.1: free to use, also in a business |

- On an i7-8700 without a graphics card, Neha answers after 3 to 5 seconds. Under one second needs a graphics card.
- Wrongly heard words, with a **computer voice**: 13% on clear sound, 17% on a phone line. Real voices are not tested yet.
- IndicConformer (AI4Bharat) may hear Hindi better. Its download needs the owner's own Hugging Face login.

---

## 4. Open-Source GitHub Repositories to Leverage

| Repository | Purpose in JNN Project | License |
| :--- | :--- | :--- |
| `egovernments/URBAN` (DIGIT PGR, archived) | Reference data model for Indian municipal grievance categories, SLAs & escalation rules | MIT |
| `pipecat-ai/pipecat` | Real-time open-source voice & multimodal agent pipeline (WebRTC + Plivo/Exotel telephony) | BSD-2 |
| `livekit/livekit` & `livekit/agents` | Google Meet / MS Teams style browser voice/video room & SIP telephony bridge | Apache-2.0 |
| `AI4Bharat/IndicConformerASR` | State-of-the-art open-source ASR for Hindi & 22 Indian languages | MIT |
| `ai4bharat/IndicF5` or Indic-Speak | Hindi voice, after tests and licence check | Check first |
| `procrastinate-org/procrastinate` | Background jobs | MIT |
| `seaweedfs/seaweedfs` | Photo and recording storage | Apache-2.0 |
| `olirice/alembic_utils` | Tracks database functions and policies | MIT |
| `clauderic/dnd-kit` | Kanban drag and drop | MIT |
| `shadcn-ui/ui` | Accessible Radix UI component foundation styled to Shopify Polaris tokens | MIT |
| `Graphify-Labs/graphify` | Turns codebase, docs, and SQL schemas into a queryable knowledge graph for AI agents | Open Source |
| `nextlevelbuilder/ui-ux-pro-max-skill` | AI design intelligence skill for cohesive production UI/UX | MIT |
| `emilkowalski/skills` (`emil-design-eng`) | Micro-interaction, easing, and purposeful animation engineering skill | MIT |
| `obra/superpowers` | Structured planning, TDD, and debugging agent skills for Claude Code | MIT |

---

## 5. AI Coding Ecosystem, Plugins, Skills, MCPs & Credit Optimization

### 5.1 Hybrid LLM Routing with OmniRoute (Saving Claude Credits)

> **Not used.** The owner dropped OmniRoute (`JNN-003`) on 4 December 2026.
To prevent burning expensive Claude Pro/API tokens on boilerplate, tests, and exploration while keeping Claude focused on architecture, art direction, and final QC:
- **Tool:** **OmniRoute** (Open-source local AI gateway, `npm install -g omniroute`, runs on `http://localhost:20128`) or **LiteLLM Proxy**.
- **How It Works:** Translates Anthropic Messages API format so Claude Code and auxiliary tools can route routine tasks across free/low-cost providers (**OpenRouter free tier, Groq, Nvidia NIM, Mistral, Gemini API**) with automatic **Fallback Combos** when rate limits hit.
- **Routing Strategy:**
  - *Tier 1 (Paid Claude / Opus-Sonnet):* Architecture reviews, UI/UX Art Direction, Security Audits, PR QC & `main` branch merges.
  - *Tier 2 (Google Antigravity / Gemini):* Core FastAPI backend, SQLAlchemy/PostGIS schemas, SLA Procrastinate workers, Pipecat voice pipeline.
  - *Tier 3 (OmniRoute Free/Fast Combo — Groq/Nvidia/OpenRouter):* Unit test generation, mock seed data (150 Jaipur wards), boilerplate CRUD, documentation sync, linting fixes.

### 5.2 Configured Agent Skills & Plugins
1. **CodeRabbit:** Automated AI code reviewer on every GitHub PR (catches OWASP flaws, N+1 SQL queries, missing RLS filters).
2. **`ui-ux-pro-max` + `taste-skill` + `impeccable-skill`:** Enforces Shopify Polaris visual polish, typography hierarchy, spacing rhythm, and real-browser verification.
3. **`emil-design-eng` + `improve-animations`:** Subtle, accessible CSS/Motion transitions (Kanban drag physics, drawer slide-ins, live call waveforms).
4. **`graphify`:** Indexes our monorepo + PostgreSQL schema into a fast dependency graph so neither Claude nor Antigravity hallucinates file paths.
5. **`superpowers` + `ralph-loop`:** Powers the `/goal` nonstop autonomous development loop (Plan → Test → Implement → Verify → Commit → Next Ticket).
6. **Optional Creative / Phase 2 Media Skills:**
   - `opencode` / `opendesign`: Open-source coding & design token automation.
   - `Hedra` / `Minimax`: Optional civic awareness video generation & expressive avatar testing for public portal announcements ("Neha Explains How to File a Complaint in 30 Seconds").
   - Google Meet / LiveKit Transcription Pipeline: Reusable transcription module for both portal voice calls and internal Nagar Nigam review meetings.

### 5.3 Secure Open-Source MCP Servers (Read-Scoped / Sandboxed)
- **GitHub MCP:** Issue/PR creation, branch inspection, CodeRabbit review ingestion.
- **PostgreSQL MCP (Read-Only for exploration / Dev DB only):** Schema inspection & query plan verification.
- **Playwright MCP:** Automated real-browser UI screenshots, responsive testing, and guest complaint E2E flows.
- **Context7 MCP:** Fetches live, up-to-date documentation for Next.js 16, FastAPI, Pipecat, Tailwind v4 (eliminates deprecated API hallucinations).
- **Semgrep / OWASP Security MCP:** Static security scanning on every backend & frontend PR.