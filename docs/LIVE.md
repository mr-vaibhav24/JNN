# Putting JNN on a live server

This page takes you from an empty server to a working site at your own address. Do the steps in order.
Each step says how to check that it worked. Steps 1 to 7 take about half a day; step 8 needs the official ward file.

The commands run on the server, in the project folder, unless a step says otherwise.
Never run the test data command (`app.seed_jaipur`) on the live server.

**Not for real citizens yet.** Before the site is announced, the items in step 12 must be done.

## 1. Choose a server

| | Website only (callers type to Neha) | With Neha's voice |
|---|---|---|
| Threads | 4 | 12 or more |
| Memory | 8 GB | 16 GB or more |
| Disk (SSD) | 40 GB | 100 GB |
| Calls with voice at once | none | about 2 on 12 threads without a graphics card |

- **System:** Ubuntu 24.04 (this is what is tried).
- **Where:** a data centre in India (for example a Mumbai or Delhi region). Citizens' phone numbers and complaints stay in India.
- **Graphics card:** not needed to start. It lets more voice calls run at once, and it is needed for
  Neha's natural voice (step 9, "Neha's natural voice"). The choice (8 December 2026) is one server with
  an **NVIDIA L4** card (24 GB) for everything, in India (for example E2E Networks, Delhi or Chennai,
  about ₹49 an hour or ₹36,000 a month without GST in December 2026; check the price page first).
  A T4 (16 GB) also works, a bit slower.
- **A second disk or place for backups**, not the server's own disk (step 6).
- **A domain** (for example `jnn.example.in`), where you can add an "A record".

## 2. Prepare the server

Log in with SSH, then:

```
sudo apt update && sudo apt -y upgrade
sudo apt -y install git nodejs ufw
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER            # then log out and in again
curl -LsSf https://astral.sh/uv/install.sh | sh
sudo ufw allow OpenSSH && sudo ufw allow 80,443/tcp && sudo ufw enable
git clone https://github.com/mr-vaibhav24/JNN.git && cd JNN
mkdir -p backups
```

Check: `scripts/server-check.sh`. It changes nothing. Lines with `NEED` must be fixed; `note` lines are fine.
At this point it still asks for `.env`, the domain and the backup key; the next steps make them.

## 3. Make `.env`

```
node scripts/make-env.mjs
chmod 600 .env
nano .env
```

`make-env` fills every password with a new random one. In `.env` set:

- `JNN_DOMAIN=jnn.example.in` (your domain, without `https://`)
- `JNN_TLS_EMAIL=` an email address; Let's Encrypt writes there if the certificate has a problem
- `JNN_WATCH_ALERT_URL=` (optional) an address that gets a message when something breaks

**Keep a copy of `.env` somewhere safe, away from the server** (a password manager or an encrypted USB stick).
Without it, the phone numbers in the database and the backups cannot be read.

## 4. Point the domain to the server

At the company where you bought the domain, add an **A record**: name `jnn` (or `@` for the whole domain), value: the server's public IP address.

Check: after a few minutes `scripts/server-check.sh` says `ok  jnn.example.in points to this server`.

## 5. First start

```
scripts/live.sh up -d --build --wait
```

The first time takes 10 to 20 minutes. It builds everything, makes the tables, loads the Nagar Nigam's complaint categories,
and gets the HTTPS certificate by itself. The same command later installs a new version (see "Updating").

Check:

```
JNN_DOMAIN=jnn.example.in bash scripts/live-test.sh
```

Every line must say `ok`. Then open `https://jnn.example.in` in a browser: the home page shows, with a padlock.

`scripts/live.sh` is the only Docker command you need: `scripts/live.sh ps` shows what runs, `scripts/live.sh logs --tail 50 api` shows the last lines of one part.

## 6. Backups, every hour

1. Make the backup key (once):
   ```
   cd apps/api
   uv run --env-file ../../.env python -m app.backup keygen ~/jnn-backup-key
   ```
   Put the printed `JNN_BACKUP_PUBLIC_KEY=...` line into `.env`.
   **Copy `~/jnn-backup-key` away from the server** (same safe place as `.env`), then delete it from the server.
   The server can make backups with the public key, but cannot read them. Only the key file can.
2. Put the `backups` folder on the second disk: mount the disk at `JNN/backups` (your provider's guide shows how).
3. Turn on the timer:
   ```
   sudo cp infra/systemd/jnn-backup.* /etc/systemd/system/
   sudo nano /etc/systemd/system/jnn-backup.service      # change YOUR-USER (two places)
   sudo systemctl daemon-reload && sudo systemctl enable --now jnn-backup.timer
   scripts/live.sh up -d --wait                          # the watcher now checks the backups too
   ```

Check: `sudo systemctl start jnn-backup.service`, then `uv run --env-file ../../.env python -m app.backup status` in `apps/api`. It must say the newest backup is fresh.

Once, before launch, practise a restore on a **second, empty** server: main README, "Backups".

## 7. The first admin

```
cd apps/api
uv run --env-file ../../.env python -m app.add_admin NIGAM_ADMIN "Your name" 98XXXXXXXX --email you@example.com
```

It asks for a password twice (at least 12 letters) and never shows it. Use `DEV_ADMIN` for the developer account.
If a password is forgotten, run the same command again: it sets a new password.

Check: log in at `https://jnn.example.in/login` with the mobile number or email and the password. Then:

- **Data keeping** page: press **Save** (3 years and 1 year are already filled in).
- Parshads and workers are **not** added here: see step 8.

## 8. The official wards, Parshads and workers

Needs the official file from the Nagar Nigam (`JNN-041`). Follow `docs/WARDS.md`: check the file, then load it.
Until then the site has no wards, and complaints cannot be filed.

Then, on the website:

1. The admin adds each ward's Parshad on the **Parshads** page (name and mobile number).
2. Each Parshad logs in with a code sent by SMS and adds the ward's workers on the **Workers** page.

SMS and WhatsApp need the company accounts first: `docs/COMPANIES.md`. Their keys go into `.env.live` (never into git).

## 9. Neha's voice (optional)

Without this step, callers on the website type to Neha. Telephone calls need it.

1. On Hugging Face, accept the terms of `ai4bharat/indic-conformer-600m-multilingual` and make a new **read** key.
2. In `.env` set:
   ```
   JNN_SPEECH_EARS=indic-conformer
   JNN_SPEECH_BUILD_GROUPS=--group conformer
   JNN_SPEECH_TRIAL=whisper-turbo
   HF_TOKEN=<the read key>
   ```
3. Download the models (about 5 GB, once): `scripts/live.sh --profile models run --rm --build models`
4. Remove `HF_TOKEN` from `.env` again. It is only needed for the download.
5. Set `JNN_SPEECH_URL=http://127.0.0.1:8002` in `.env`, then `scripts/live.sh up -d --build --wait`.
   `scripts/live.sh` adds the speech part by itself once this is set.

Check: on `https://jnn.example.in/talk-to-neha`, press the microphone and say "मेरी गली की लाइट बंद है". Neha should ask for the ward.

**How many calls at once?** Measure it on this server (it files nothing):

```
cd apps/voice-ai && uv sync && cd ../..
set -a; . ./.env; set +a
apps/voice-ai/.venv/bin/python scripts/phone_call_test.py --no-complaint --calls 2
```

Try 1, 2, 4 calls. Choose the largest number where "95 of 100 within" stays under about 4 seconds and nothing is broken,
and set it as `JNN_NEHA_MOST_CALLS` in `.env`. On a 12-thread computer without a graphics card it was 2.
Needs `JNN_PHONE_STREAM_KEY` (step 10, part 1).

**Neha's natural voice (needs an NVIDIA graphics card).** Indic Parler-TTS (AI4Bharat, Apache 2.0) speaks
each sentence with its own feeling and sounds like a person on the phone. Without a card it takes about
9 seconds per second of speech, so it is only used on a card.

1. Install the card's driver (version 560 or newer) and the NVIDIA Container Toolkit:
   `sudo apt install -y ubuntu-drivers-common && sudo ubuntu-drivers install`, restart, then follow
   NVIDIA's "Installing the NVIDIA Container Toolkit" page for Ubuntu. Check: `nvidia-smi` shows the card.
2. On Hugging Face, accept the terms of `ai4bharat/indic-parler-tts` and put a **read** key in `.env` as `HF_TOKEN`.
3. Download the voice (3.8 GB, once): `scripts/live.sh --profile gpu-voice-model run --rm --build natural-voice-model`
4. Remove `HF_TOKEN` from `.env` again.
5. Set `JNN_VOICE_URL=http://127.0.0.1:8003` in `.env`, then `scripts/live.sh up -d --build --wait`.
   `scripts/live.sh` adds the natural voice by itself once this is set. The first start takes a few minutes.
6. Check: `scripts/live.sh logs --tail 5 natural-voice` and talk to Neha on `/talk-to-neha`.
   Then measure the calls at once again (above): on the card the number should be higher.

To go back to the old voice, empty `JNN_VOICE_URL` and run step 5 again.

**Hearing on the card too.** The settings exist (`JNN_SPEECH_DEVICE=cuda`), but the speech part is built for the CPU today.
Using the card for hearing needs a build with the graphics-card versions of PyTorch and onnxruntime, tried on that server.
Ask Claude to do it once the server is there; the CPU is fast enough for hearing (0.7 s).

## 10. Telephone (Exotel)

1. Make a long random word and put it in `.env` as `JNN_PHONE_STREAM_KEY`: `openssl rand -hex 24 | sed 's/^/JNN_PHONE_STREAM_KEY=/' >> .env`
2. Follow `docs/COMPANIES.md`, sections 3 and 4.
3. Call the number from your own phone and file a test complaint. Then close it as the admin.

## 11. Updating

```
scripts/update.sh
```

It makes a backup, gets the newest version from GitHub, starts it (new tables are made by themselves) and runs the checks.
It stops if files of the project were changed on the server.

**If an update goes wrong:** `git log --oneline -5` shows the versions. `git checkout <the version before>` and `scripts/live.sh up -d --build --wait`
go back to the old program. If the tables were already changed, restore the backup made by `update.sh` (main README, "Backups"), then `git checkout main`.

## 12. Before real citizens use it

All of these are in `docs/OWNER.md`:

- the official wards and Parshads (step 8)
- written permission from the Nagar Nigam
- the consent wording, approved
- a test by an outside security person, on this server
- a restore practised once (step 6)
- one real SMS, one WhatsApp message and one telephone call to your own phone

Then, on launch day, set `JNN_SEARCH_ENGINES=on` in `.env` and run `scripts/live.sh up -d --wait`.
Google and other search engines may then show the public pages; staff, worker and developer pages stay hidden.
Until then every page tells search engines to stay away.

## When something is wrong

| You see | Look at |
|---|---|
| The site does not open | `scripts/live.sh ps`: every part should be `healthy` |
| No padlock / certificate error | `scripts/live.sh logs traefik`; is the A record right (step 4)? Ports 80 and 443 open? |
| A part keeps restarting | `scripts/live.sh logs --tail 100 <part>` |
| An alert message | `scripts/live.sh logs watch` says what broke |
| The disk is full | `df -h`; old backups are removed after `JNN_BACKUP_KEEP_DAYS` days |
