# Connecting MSG91, WhatsApp and Exotel

Chosen on 3 December 2026. The code is ready. Only the owner can open the accounts, because they need the owner's documents and payment. Never put a real key in Git: keys go only in the `.env` file on the server.

## 1. MSG91 (SMS)

1. Open a business account at MSG91.
2. Register the sender name and **every text below** on DLT (a rule in India), then add them in MSG91.
3. Use the words **exactly** as below. In MSG91, name the blank marked (1) `VAR1` and the blank marked (2) `VAR2`.
4. Put the MSG91 key in `JNN_SMS_KEY`.
5. Put the MSG91 template number of each text in `JNN_SMS_TEMPLATES`, like `{"REMINDER_1": "number", "CODE": "number"}`.

(1) is the complaint number, or the login code in `CODE`. (2) is a link on our own website, so the website address must be allowed in DLT too. Do not turn on the MSG91 link shortener: these links are secret.

| Name | Words |
|---|---|
| `TICKET_CREATED` | JNN: शिकायत (1) दर्ज हो गई है। |
| `TASK_ASSIGNED` | JNN: आपको नया काम मिला है: (1)। |
| `TASK_CANCELLED` | JNN: काम (1) अब आपके पास नहीं है। |
| `REMINDER_1` | JNN: याद दिलाना: काम (1) पूरा करें। |
| `REMINDER_2` | JNN: दूसरी बार याद दिलाना: काम (1) तुरंत पूरा करें। |
| `ESCALATED` | JNN: शिकायत (1) समय पर पूरी नहीं हुई। कृपया कर्मचारी बदलें। |
| `SLA_BREACHED` | JNN: शिकायत (1) नगर निगम को भेजी गई है। |
| `NO_WORKER_AVAILABLE` | JNN: शिकायत (1) के लिए कोई कर्मचारी खाली नहीं है। |
| `APPROVAL_REQUEST` | JNN: शिकायत (1) का काम पूरा बताया गया है। देखें: (2) |
| `APPROVAL_REMINDER` | JNN: कृपया बताएँ, शिकायत (1) ठीक हुई? (2) |
| `TICKET_MERGED` | JNN: शिकायत (1) एक मिलती शिकायत से जोड़ दी गई है। |
| `OTHER` | JNN: शिकायत (1) में नई जानकारी है। |
| `CODE` | JNN: आपका कोड (1) है। इसे किसी को न बताएँ। |

## 2. Meta (WhatsApp)

1. Open a WhatsApp Business account with Meta and add a phone number.
2. Make one template in Hindi (`hi`) for each text above, except `CODE`. Use the same words and blanks.
3. Name them: `jnn_ticket_created`, `jnn_task_assigned`, `jnn_task_cancelled`, `jnn_reminder_1`, `jnn_reminder_2`, `jnn_escalated`, `jnn_sla_breached`, `jnn_no_worker_available`, `jnn_approval_request`, `jnn_approval_reminder`, `jnn_ticket_merged`, `jnn_other`.
4. Put the phone number's id in `JNN_WHATSAPP_PHONE_ID` and the key in `JNN_WHATSAPP_KEY`.

WhatsApp is tried first. If it fails, the SMS is sent. Login codes always go by SMS.

## 3. Exotel (reminder calls)

1. Open an account at Exotel and get a phone number.
2. Make a call flow with one Greeting. Record or type these words:

   > नमस्ते, मैं नेहा, जे एन एन की कंप्यूटर आवाज़ हूँ। आपकी कुछ शिकायतें देर से चल रही हैं। कृपया जे एन एन खोलकर उन्हें जल्दी पूरा करवाएँ। धन्यवाद।

   Better: use Neha's own voice, so the call sounds like Neha on the website. On the speech server's computer, in `apps/speech`, run
   `python -m speech.say "<the words above>" greeting.wav`
   and upload `greeting.wav` as the Greeting's recording. It is made for telephones (8 000 numbers a second, one voice, 16-bit).
3. Fill in: `JNN_PHONE_ACCOUNT` (account SID), `JNN_PHONE_KEY` (API key), `JNN_PHONE_TOKEN` (API token), `JNN_PHONE_NUMBER` (the Exotel number) and `JNN_PHONE_FLOW` (the number of the call flow).
4. If your account is in Mumbai, set `JNN_PHONE_HOST=api.in.exotel.com`.

Calls go only to workers and Parshads, only from 8 in the morning to 9 in the evening. The words never change, so a call can never say anything about a citizen.

## 4. Exotel (citizens call Neha)

Neha must be able to hear and speak first: see "Neha's voice" in `infra/README.md`.

1. Make a long random word (32 letters or more). Put it in `JNN_PHONE_STREAM_KEY` in `.env` and start the server again.
2. Ask Exotel to turn on **Voicebot** (streaming in both directions) for the account.
3. Make a call flow with one **Voicebot** part. Its address is:
   `wss://exotel:THE-RANDOM-WORD@YOUR-DOMAIN/voice/phone?sample-rate=16000`
4. Connect the phone number to this flow.

What a caller hears: Neha says that she is a computer, says what is kept, and asks for a yes (or key 1; key 2 is English). Without a yes nothing is kept. The mobile number can be spoken or typed on the keys. Phone calls are **not recorded**, and what is said is not written down. Only the complaint is kept.

The caller's number and all details are read back, and a complaint is saved only after a clear yes.

## 5. Try it

Before the Exotel account exists, the telephone line can be tried on your own computer. With Neha, the speech server and the main server running:

```
set -a; . ./.env; set +a
apps/voice-ai/.venv/Scripts/python scripts/phone_call_test.py --save call.wav
```

A made-up caller (a computer voice) talks to Neha in exactly Exotel's format: reports a street light in ward 72, gives an address and a name, and presses 1. It prints what Neha said, how many seconds she needed each time, and saves the whole call to listen to. A test complaint is filed.

Send one message and one call to your own phone before turning them on for everyone. Nothing here has been tried with a real company yet: the tests use made-up ones.

Where the formats come from (read on 3 December 2026): MSG91 "Send SMS" (`docs.msg91.com/sms/send-sms`) and Exotel "Connect to flow" (`developer.exotel.com/docs/voice-v1/api-reference/connect-to-flow`), and Exotel "Voicebot" streaming (`developer.exotel.com`).
