# UI/UX & Design System Guide — Jaipur Nagar Nigam (Shopify Polaris Civic Edition)

> **Art Director:** Agent Claude (`ui-ux-pro-max`, `taste-skill`, `emil-design-eng`, `impeccable-skill`, `improve-animations`)

---

## 1. Visual Philosophy: "Civic Trust Meets Shopify Clarity"

Government portals in India often fail because they are visually cluttered, overwhelming, and slow on budget smartphones. We solve this with two harmonious design surfaces:

1. **Public Citizen Portal (`/`, `/complain`, `/track`, `/ward/[no]`):**
   - Warm, welcoming, ultra-legible **Pink City Civic Modernism** — subtle Jaipur Terracotta/Sandstone accent (`#C84B31` / `#D95D39`) paired with crisp white cards, big touch targets (`min 48px`), bilingual **English + Hindi (Devanagari)** labels, and zero cognitive overload.
2. **Admin, Parshad & Developer Workspaces (`/nigam`, `/parshad`, `/dev`):**
   - **Shopify Polaris-Inspired Admin UI:** Calm neutral canvas (`#F1F1F1`), deep charcoal navigation shell (`#1A1A1A`), crisp `#FFFFFF` surface cards with subtle `1px solid #E3E3E3` borders, refined `12px` card radii, high-density scan-friendly **Index Tables**, and tactile **Jira-style Kanban cards**.

---

## 2. Design Tokens (CSS Variables / Tailwind v4)

```css
:root {
  /* Shopify Polaris-Inspired Surfaces */
  --surface-canvas: #F1F1F1;       /* Main dashboard background */
  --surface-card: #FFFFFF;         /* Elevated content cards */
  --surface-subdued: #F7F7F7;      /* Table headers, secondary panels */
  --surface-sidebar: #1A1A1A;      /* Shopify-style dark left rail */
  --surface-sidebar-hover: #2A2A2A;
  --surface-topbar: #1A1A1A;       /* Unified dark top search/command bar */

  /* Borders & Dividers */
  --border-subtle: #E3E3E3;
  --border-strong: #C9CCCF;

  /* Text Hierarchy */
  --text-primary: #303030;
  --text-secondary: #616161;
  --text-muted: #8A8A8A;
  --text-on-dark: #F1F1F1;

  /* Civic Brand & Semantic Status */
  --brand-primary: #1F514C;        /* Deep Civic Emerald (Shopify Admin action vibe) */
  --brand-jaipur: #C84B31;         /* Subtle Pink City Terracotta (Public portal CTA accent) */
  --status-todo-bg: #EEF2FF;       --status-todo-text: #3730A3;
  --status-progress-bg: #FEF3C7;   --status-progress-text: #92400E;
  --status-approval-bg: #E0F2FE;   --status-approval-text: #075985;
  --status-closed-bg: #DCFCE7;     --status-closed-text: #166534;
  --status-delayed-bg: #FEE2E2;    --status-delayed-text: #991B1B;

  /* Radii & Shadows */
  --radius-card: 12px;
  --radius-control: 8px;
  --radius-pill: 9999px;
  --shadow-card: 0 1px 0 0 rgba(26, 26, 26, 0.07), 0 1px 3px 0 rgba(0, 0, 0, 0.04);
}
```

### Typography
- **Latin UI Font:** `Inter` (weights 400, 500, 600, 700; `tabular-nums` mandatory on all KPI counters, Ward numbers, and Ticket IDs).
- **Devanagari / Hindi Font:** `Noto Sans Devanagari` (paired cleanly with Inter so Hinglish & Hindi text renders crisply without vertical clipping).
- **Monospace (Ticket IDs, Dev Portal, API Keys):** `JetBrains Mono`.

---

## 3. Core Page Blueprints (The 4 Polaris Shapes)

Following Shopify Polaris's proven information architecture, every admin entity inherits 4 repeatable page shapes:

1. **Overview / Command Dashboard:**
   - Top 4 KPI Metric Cards (`Total Queries`, `Completed`, `In Progress`, `Delayed / Escalated`) with subtle trend sparklines.
   - Actionable Alert Banner when tickets hit `escalation_level = 1` ("3 complaints have missed 2 reminders — Reassign Now").
   - Ward Performance Chart + Recent Activity Stream.
2. **Dual-View Complaint Workspace (List + Jira Kanban):**
   - Unified top toolbar: Search bar, Saved Filter Tabs (`All`, `Delayed`, `Street Light`, `Safai`, `Voice AI Calls`), and a prominent `[ List View | Board View ]` segmented switcher.
   - **List / Card View:** Polaris IndexTable with sticky header, status pills, SLA countdown badge (`2h left` / `Overdue 5h`), assigned worker avatar, and quick slide-over Detail Drawer.
   - **Kanban / Scrum Board:** 4 horizontal columns (`Generated / To Do`, `Assigned / In Progress`, `Citizen Approval`, `Closed`). Cards show Ticket ID, Category icon, Colony/Mohalla, Worker chip, Reminder counter (`🔔 2/2`), and Audio icon if filed via Neha AI.
3. **Slide-Over Detail Drawer & Two-Column Detail Page:**
   - **Left Column (65%):** Complaint summary, Before/After photo comparison slider, Neha AI audio player + Hinglish transcript, Worker/Parshad timeline comments.
   - **Right Column (35%):** Sticky metadata card — Ward, Assigned Worker dropdown (one-click Reassign), SLA timer, Citizen contact card (masked for Workers), Audit log.
4. **Public Interactive Homepage & Google Meet-Style "Talk to Neha" Room:**
   - **Homepage:** Clean split hero — Left: *"Apne Ward ki Samasya 30 Second mein Darj Karein"* + primary buttons (`File Complaint` | `Talk to Neha AI`); Right: Live interactive Jaipur Ward Map preview & real-time resolution stats.
   - **Talk to Neha (`/talk-to-neha`):** Dark-mode Meet/Teams aesthetic — Centered animated audio orb for Neha, citizen mic waveform, bottom floating control dock (`Mute`, `Switch to Hindi/English`, `End Call`), and a live right-hand side panel showing extracted fields (`Name`, `Address`, `Ward 72`, `Street Light`) ticking green in real time as Neha listens!

---

### Screens for special cases
- **Needs worker:** red badge and an "Assign worker" button.
- **Wrong ward:** "Ask to move" button; shows "Waiting for Nagar Nigam".
- **Duplicate:** grey badge and a link to the main ticket.
- **Auto-closed:** different badge from citizen-approved.
- **Approval page:** photo first, then two large buttons. Nothing happens until one is pressed.
- **Consent:** separate, unticked boxes in Hindi and English.

## 4. Motion & Micro-Interaction Guidelines (`emil-design-eng`)

- **Purposeful, Never Sluggish:** UI transitions stay between `150ms–240ms` using `cubic-bezier(0.2, 0, 0, 1)` (snappy ease-out).
- **Kanban Physics:** Subtle `scale(1.02)` lift + soft elevation shadow while dragging a ticket card; crisp snap into column.
- **Reduced Motion:** Full support for `prefers-reduced-motion: reduce`.
- **No drag to Closed:** the Closed column refuses drops and says "Only the citizen can confirm this".
- **Feedback States:** Every button shows immediate loading spinner/optimistic confirmation; toast notifications appear bottom-center (Shopify Polaris style) with Undo where safe.