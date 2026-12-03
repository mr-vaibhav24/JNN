# Design rules: the Pink City look

The owner chose this look on 4 December 2026 (`JNN-052`).

- **See it live:** `/dev/style-guide` (only on a developer's computer).
- **Colours and shapes:** `apps/web/src/app/globals.css`.
- **Shared parts:** `apps/web/src/components/`.

If this page and the code differ, fix one of them in the same change.

---

## 1. The idea

Jaipur is the Pink City. The website feels like its evening: a maroon sky, sandstone pink walls and warm lamp gold.

1. **One look for everyone.** Citizens, Parshads, the Nagar Nigam and workers see the same colours and parts.
2. **One main job on each screen,** and one strong button.
3. **Ornaments stay quiet.** They never make words harder to read.
4. **The palace tells the truth.** The palace on the home page has 150 windows, one for each ward. The share of lit windows is the share of solved complaints.

Not official: no government logo or seal until the Nagar Nigam allows it.

---

## 2. Colours

Use the names, never the numbers. Then dark mode works by itself.

| Name | Light | Dark | Used for |
|---|---|---|---|
| `canvas` | `#fbf5f1` | `#170d12` | The page |
| `card` | `#fffdfc` | `#22151b` | Boxes |
| `wall` | `#f5ddd2` | `#35202a` | Sandstone: page heads, arches |
| `brand` | `#7a1f3d` | `#f3b7a2` | Main buttons, headings |
| `rose` (`brand-jaipur`) | `#a8394f` | `#f29f98` | Small drawings, links |
| `gold` | `#b9822b` | `#e4b561` | Thin lines, stars |
| `ink`, `ink-2` | `#2a1520`, `#6b5359` | `#f7ede8`, `#c6aeb3` | Words, less important words |
| `sidebar` | `#380f20` | `#10070b` | Staff menu |

| Status | Name | Colour |
|---|---|---|
| Waiting | `todo` | Blue |
| Work started | `progress` | Amber |
| Waiting for citizen | `approval` | Teal |
| Closed | `closed` | Green |
| Late, or a problem | `delayed` | Red |

- A colour never speaks alone. A word always stands next to it.
- Words need a contrast of at least 4.5 : 1, the edge of a field 3 : 1. A test checks this in light and dark (`contrast.test.ts`).

---

## 3. Letters

| Use | Font | Class |
|---|---|---|
| The name, big headings, big numbers | Rozha One (English and Hindi) | `font-display` |
| Everything else | Inter and Noto Sans Devanagari | (normal) |
| Complaint numbers | Monospace | `font-mono` |

- Rozha One only for big words. It is hard to read when small.
- Numbers that are compared use `tabular-nums`.
- The fonts are part of the website. Nothing is loaded from other companies.

---

## 4. Shapes

| Shape | Rule |
|---|---|
| Box | 16 px round corners, a thin line, a soft shadow |
| Button, field | 12 px round corners, at least 44 px high |
| Arch | Around the drawing of a thing: `ArchIcon` |
| Row of arches | `.arches`, under the head of a page |
| Stone lattice | `.jaali`, very faint. Put it on its own empty layer |
| Evening sky | `.night` for the home page, `.dusk` for bands of text |

---

## 5. Parts

Use these before you make a new one.

| Part | What it does |
|---|---|
| `Button`, `Field`, `control`, `Check`, `FilePick` | Buttons and fields |
| `Segment` | Two to four choices in one row |
| `StepRow` | Where you are in a form with steps |
| `Badge`, `StatusBadge` | A status with its word |
| `Kpi` in `KpiRow` | Number boxes. No box is left alone in a line |
| `Card`, `Fold`, `PageHead`, `Fact`, `Tip` | Boxes, questions and answers, heads, short facts |
| `Table` | A table. On a phone or tablet each row becomes a card |
| `Timeline`, `Progress`, `TrendChart`, `BarList` | What happened, how far, charts |
| `Empty`, `Loading`, `ErrorNote`, `Done` | Nothing there, waiting, problem, finished |
| `useToast`, `useAsk` | Short messages with Undo, and the question box |
| `Dropdown` | A menu in the head of the page |
| `Palace`, `Kites`, `Logo` | Pink City drawings, made of code, not of pictures |

---

## 6. Drop-down lists

- A list in a form is a real `<select>`, drawn in our look: round box, big lines, a tick at the chosen line. It works with the keyboard, a screen reader and a phone.
- An older browser shows its usual list. Nothing breaks.
- A menu in the head is a `Dropdown`. It closes with Escape, after a choice, and when something else is pressed.

## 7. Scrollbars

- Thin, round and sandstone pink. Darker when the mouse is on it. Light on dark menus.
- The same inside lists and boxes. The one inside an open drop-down list is in `public/list.css`, because the website builder cannot read those lines yet.
- A long page never scrolls sideways.

## 8. Phones and tablets

- Citizens and workers have a bar at the bottom with their main pages. The staff menu becomes a bar at the top.
- Tables become cards below 1024 px.
- The main button of a form stays in view.
- Check at 375 px, 800 px and on a computer.

## 9. The complaint form

Four short steps: **Problem, Place, You, Check.**

- All steps stay on the page, so nothing that was typed is lost.
- The phone's back button goes one step back.
- "Check" shows everything, with a "Change" button for each part.
- A mistake is shown at its field, and the page moves there.

## 10. The question box

Anything that cannot be undone asks first with `useAsk`: "Are you sure?" The safe answer is "No, go back". Never use the browser's own question box.

## 11. Language and look

- Every word is in `src/locales/en.json` and `hi.json`. A test checks that both have the same words.
- The choice of language and of light or dark is kept in two small cookies, `jnn-language` and `jnn-theme`. The server reads them, so the first picture is already right. They hold nothing about the person.

## 12. Movement

- Short: 150 to 260 ms, quick start, soft end. A lamp may take 600 ms.
- Slow movement only for the kites on the home page and for Neha's circle.
- If the person asked their device for less movement, nothing moves.

## 13. Special cases

- **Needs a worker:** red badge and a button to choose one.
- **Wrong ward:** button "Ask to move", then "Waiting for Nagar Nigam".
- **Same complaint twice:** grey badge and a link to the main complaint.
- **Closed without an answer:** its own badge, not the green one.
- **Citizen's answer page:** photos first, then two big buttons. Nothing happens until one is pressed.
- **Closed column of the board:** takes no cards. Only the citizen can close a complaint.
- **Permission boxes:** separate and empty at the start, in Hindi and English.

## 14. Check before a page is finished

1. Phone, tablet, computer.
2. English and Hindi, light and dark.
3. Keyboard only. The place where you are is always visible.
4. Every button and field has a name. One main heading. Nothing smaller than 24 px to press, main buttons 44 px.
5. Empty, loading and problem are shown too.
