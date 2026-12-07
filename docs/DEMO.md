# Demo for Nagar Nigam officers (JNN-044)

The officers see the site working before they decide. **No permission is needed for this demo.** It is a
presentation with made-up data and it is not a public service. Their written permission is asked for
**after** the demo, and is needed before real citizens use the site (`docs/OWNER.md`, section 5).

## 1. Before the day

1. Run the site on your laptop or the test server (main `README.md`, "Everything together").
   Never on the live server.
2. Add the made-up complaints, so the charts and lists are full:

       cd apps/api
       uv run --env-file ../../.env python -m app.seed_demo

   This adds about 320 complaints from the last 60 days in about 60 wards. They are in every state (new,
   in progress, waiting for the citizen, closed, reopened, some late) and come with their history and
   star ratings. Wards 44 and 72 also get three news items each. Running it again changes nothing.
   Nobody gets an SMS.
3. Keep `JNN_SEARCH_ENGINES=off` (the normal setting), so search engines stay away.
4. Open these in separate browser windows, and log in once. The password for all of them is
   `JNN_DEMO_PASSWORD` in `.env`:

   | Window | Log in as | Shows |
   |---|---|---|
   | Citizen (a phone, or a narrow window) | no login | the public site |
   | Worker (a phone if you can) | `worker721@example.com` | the worker's tasks |
   | Parshad | `parshad72@example.com` | ward 72 only |
   | Nagar Nigam | `nigam@example.com` | the whole city |

5. Try the whole demo once, the day before.

## 2. What to say first (1 minute)

- "This is a test version with made-up data. No real citizen has used it."
- "The wards on the map are test squares. The official ward map comes from you."
- "We are not asking you to launch it today. We ask you to look at it and tell us what to change."

## 3. The demo (about 15 minutes)

| Step | Window | Do | Point out |
|---|---|---|---|
| 1 | Citizen | Open the home page. Switch to हिन्दी and back. | Works in Hindi and English, on a phone, with big buttons. |
| 2 | Citizen | **File a test complaint**: street light, ward 72, a photo, made-up name and number. | Four short steps. A complaint number is given at once. |
| 3 | Citizen | Open **Track** and type the number. | Anyone with the number sees the status, but no name, phone or address. |
| 4 | Worker | The new task is in **To do**. Press **Start work**, add a before and an after photo, press **Finish work**. | Photos carry the place they were taken. Works without signal and is sent later. |
| 5 | Citizen | Open the approval link (`uv run --env-file ../../.env python -m app.dev_messages` shows it; on a live site it comes by SMS). Give 5 stars. | **Only the citizen closes the complaint.** Saying "not done" sends it back to the worker. |
| 6 | Parshad | Open **Overview**, then the complaint list. | The Parshad sees only the own ward. Late complaints are marked; reminders and escalation are automatic. |
| 7 | Nagar Nigam | Open **City**, the map, and **Reports**. Print the list as a PDF. | Every ward in one place: late work, ratings, time taken. |
| 8 | Nagar Nigam | Open **Time limits** and **Activity**. | The Nigam sets the time limit of each kind of problem. Every change and every look at a phone number is recorded. |
| 9 | Citizen | Open the ward page `/W72`. | Each ward has its own page with the Parshad, numbers and news. |
| 10 | Citizen | (If Neha is running) **Talk to Neha** in Hindi. | A complaint by voice, for people who do not type. |

If something does not work, say so, and go on to the next step.

## 4. Questions officers often ask

| Question | Answer |
|---|---|
| Where is the data kept? | On one server that we choose together, in India. Phone numbers are stored locked; only staff who need them can see them, and each look is recorded. |
| Can a Parshad see other wards? | No. The database itself refuses it, not only the screen. |
| Can a worker close work without doing it? | No. The worker needs an after photo taken at the place, and only the citizen closes the complaint. With no answer for 3 days it closes by itself. |
| What if the complaint is in the wrong ward? | The Parshad asks for a move and the Nigam decides. The complaint number stays the same. |
| Does it use the Nigam's official categories? | Yes: the 34 categories and 181 sub-categories of the Nigam's own portal. |
| Can a citizen delete the data? | Yes, from the privacy page. Keep-times are set by the Nigam. |

## 5. What to ask for at the end

The list in the draft letter (`docs/OWNER.md`, section 5):

1. Permission to try it in one ward, with dates.
2. Written permission to use the Nagar Nigam's name on the site, for that trial.
3. The official ward borders, zones and Parshads (`docs/WARDS.md`).
4. The official complaint types and time limits.
5. One officer who decides questions about citizens' data.

Write down what the officers want changed, and add it to `docs/ROADMAP.md`.

## 6. After the demo

- Remove the made-up data before any real use: the live server never gets it (`docs/LIVE.md`).
- When the written permission arrives, mark `JNN-044` as done in `docs/ROADMAP.md`.
