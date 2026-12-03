# Screen plan: Jaipur Nagar Nigam

Every screen of the website. All of them are built and have the Pink City look (`JNN-052`). The rules are in `DESIGN.md`.
Rule for all of them: works on a phone, in Hindi and English, with the keyboard, and with test data only.

## Order of work

| Step | What | Ticket |
| :---: | :--- | :--- |
| 1 | One shared look: side menu with groups and drawings, dark mode, loading and empty boxes, charts | `JNN-046` |
| 2 | Public pages | `JNN-047` |
| 3 | Parshad pages | `JNN-048` |
| 4 | Admin pages | `JNN-049` |
| 5 | Worker pages | `JNN-050` |
| 6 | Pink City look for every page, complaint form in four steps | `JNN-052` |

## Public (no login)

| Address | Screen | State |
| :--- | :--- | :--- |
| `/` | Home: a palace with 150 windows; lit windows show solved complaints | Built |
| `/complain`, `/track`, `/approve/…` | Complaint in four short steps, tracking, citizen's answer | Built |
| `/talk-to-neha`, `/call-back` | Neha, ask for a call | Built |
| `/services` | All problem types with the planned time | Built |
| `/wards`, `/ward/[no]` | All wards by zone with a map, one ward with the Parshad's photo | Built |
| `/events` | News from all wards | Built |
| `/help` | Common questions | Built |
| `/about` | How the service works, languages and access | Built |
| `/survey/…`, `/privacy` | Survey, my data | Built |
| Not found, error, loading | Help when something goes wrong | Built |

## Parshad (ward corporator)

| Address | Screen | State |
| :--- | :--- | :--- |
| `/staff/overview` | First page: numbers, 30-day chart, problem types, latest activity | Built |
| `/staff` | Complaints: list, board, details | Built |
| `/staff/workers` | Team | Built |
| `/staff/reports` | Charts, team results, downloads | Built |
| `/staff/directory`, `/staff/callbacks` | People, call-backs | Built |
| `/staff/events`, `/staff/surveys`, `/staff/messages` | Public news, surveys, chat | Built |
| `/staff/account` | My account, language, dark mode, log out | Built |

## Nagar Nigam admin (all of the above, for every ward, and)

| Address | Screen | State |
| :--- | :--- | :--- |
| `/staff/city` | Zones, ward map coloured by delay, wards, goals | Built |
| `/staff/parshads` | All Parshads and empty wards | Built |
| `/staff/limits` | Deadlines for each problem type, working hours, holidays | Built |
| `/staff/keeping` | How long data is kept | Built |
| `/staff/activity` | Who did what, and when | Built |

## Worker

| Address | Screen | State |
| :--- | :--- | :--- |
| `/worker` | Tasks in three groups: to do, waiting, finished | Built |
| `/worker/messages` | Chat | Built |
| `/worker/me` | My account | Built |

## Not planned without the project owner

Official ward borders (the map shows test squares until then), terms and consent wording, real phone numbers and office addresses,
official logo, and anything that says this is an official website.
