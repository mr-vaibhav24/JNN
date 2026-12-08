# What only the owner can do

Everything that can be built without you is built. This page lists the rest, in a good order.

## 1. The list

| # | What to do | Ticket | How long | Guide |
|---|---|---|---|---|
| 1 | Turn on protection for `main` on GitHub | 001 | 5 minutes | Section 2 |
| 2 | Try the website on a real phone | 051 | 1 hour | Section 3 |
| 3 | ~~Read and approve the permission sentences~~ Approved on 8 December 2026 (`v1`) | 040 | Done | Section 4 |
| 4 | Show the demo to Nagar Nigam officers, then send the letter (permission and ward file) | 044, 041, 059 | 1 hour for the demo; the answer takes weeks | `docs/DEMO.md`, then section 5 |
| 5 | Open accounts: MSG91, Meta WhatsApp, Exotel | 024, 032, 033 | 1 to 3 weeks | `docs/COMPANIES.md` |
| 6 | Choose a server (with an NVIDIA L4 graphics card, for the natural voice) and a domain, then set it up | 037, 008, 068 | 1 day | `docs/LIVE.md` |
| 7 | Choose a second place for backups, and who keeps the key | 037 | 1 hour | Main README, "Backups" |
| 8 | ~~Press **Save** on "Data keeping"~~ Not needed: the live setup saves 3 years and 1 year by itself | 040 | Done | An admin can still change them |
| 9 | Record the 10 test complaints in your own voice, then let a few people talk to Neha | 029, 055, 035 | 30 minutes, then 1 day | Section 6 |
| 10 | Ask an outside security person for a test | 036 | 1 to 2 weeks | After the server is ready |

Only if you want them:

| What | Ticket | What it needs |
|---|---|---|
| Neha answers in about 1 second instead of 3 to 5, in her natural voice | 028, 068 | **Chosen (8 December 2026).** Rent the server with an NVIDIA L4 card (row 6), then `docs/LIVE.md` step 9, "Neha's natural voice" |
| Compare other companies' voice models with ours (test site, made-up callers only) | 069 | Make a key on dashboard.sarvam.ai and/or console.groq.com, then put it in `/dev/companies` and press "Compare now" at the bottom; switch a company on to hear it in a call |
| The questions of the Ward 44 form | None | The form needs a login. Copy its questions and send them |

## 2. Protect `main`

On GitHub: **Settings → Branches → Add branch protection rule**. Branch name: `main`. Turn on **Require status checks to pass before merging**. Turn off force pushes and deletions. Leave the rule open for your own account, because Claude pushes to `main` with it.

## 3. Try it on a real phone

Use an Android phone and, if you can, an iPhone. Use test names only.

| Page | Check |
|---|---|
| `/complain` | Four steps: choose the problem and take a photo, allow the location, your name and number, check and send. You get a number |
| `/track` | Your number shows the status |
| `/worker` | Open a job, press the map button, take the "after" photo, finish |
| The link that the citizen gets | Approve with stars. Try again with another complaint and refuse |
| `/talk-to-neha` | Speak in Hindi and in English. Try it in a noisy street too |
| Any page | Change to Hindi. Change to dark. Open a drop-down list. Turn the phone sideways. Make the letters bigger |

Write down what was hard to read, hard to press or slow.

## 4. Permission sentences to approve

Citizens agree to these words. The owner approved them on 8 December 2026; they are saved as version `v1`.
If the Nagar Nigam or a lawyer asks for other words, change them here and on the pages, and raise the
version (`CONSENT_VERSION` in `apps/api/app/privacy.py`).

| Where | English | Hindi |
|---|---|---|
| Complaint form | I agree that my details may be used to solve this complaint. | मैं सहमत हूँ कि मेरी जानकारी इस शिकायत को हल करने के लिए इस्तेमाल हो। |
| Complaint form (optional) | Optional: also add me to my ward's contact list. | वैकल्पिक: मुझे मेरे वार्ड की संपर्क सूची में भी जोड़ें। |
| Call-back form | You may call this number about my problem. It is deleted after the call. | मेरी समस्या के लिए इस नंबर पर कॉल कर सकते हैं। कॉल के बाद यह मिटा दिया जाता है। |
| Survey (only if the citizen gives a name) | My name, phone and answers may be saved, and the ward office may contact me. | मेरा नाम, फ़ोन और जवाब सहेजे जा सकते हैं और वार्ड कार्यालय मुझसे संपर्क कर सकता है। |
| Neha on the website | My name, phone, address and problem may be used for my complaint. | मेरा नाम, फ़ोन, पता और समस्या मेरी शिकायत के लिए इस्तेमाल हो सकते हैं। |
| Neha on the website (optional) | The sound and the words of this call may be saved (optional). | इस बातचीत की आवाज़ और शब्द सहेजे जा सकते हैं (वैकल्पिक)। |
| Neha on the website (optional) | The saved sound and words may be used to improve Neha (optional). | सहेजी गई आवाज़ और शब्द नेहा को बेहतर बनाने में इस्तेमाल हो सकते हैं (वैकल्पिक)। |
| Neha on the telephone | Hello, I am Neha, a computer helper. To file a complaint, your name, number and address are kept. Do you agree? Say yes or press 1. | नमस्ते, मैं नेहा हूँ, कंप्यूटर सहायक। शिकायत दर्ज करने के लिए आपका नाम, नंबर और पता रखा जाएगा। क्या आप सहमत हैं? हाँ जी बोलें या एक दबाएँ। अंग्रेज़ी के लिए दो दबाएँ। |
| Privacy page | We save your name, mobile number, the address of the problem, and your photos. We use them to solve your complaint, and for the ward contact list only if you choose it. When you talk to Neha, the sound and the words are saved only if you allow it. | हम आपका नाम, मोबाइल नंबर, समस्या का पता और फ़ोटो रखते हैं। इनका उपयोग शिकायत हल करने के लिए होता है। वार्ड की संपर्क सूची में नाम केवल आपकी अनुमति से जुड़ता है। नेहा से बातचीत की आवाज़ और शब्द केवल आपकी अनुमति से रखे जाते हैं। |

Telephone calls are not recorded. Complaints and contacts are kept for 3 years, calls and messages for 1 year.

## 5. Letter to the Nagar Nigam (draft)

Send it after the demo (`docs/DEMO.md`): no permission is needed to show the test version to the
officers. Fill in the parts in [brackets]. Ask someone to check the Hindi if you send it in Hindi.

> To: The Commissioner, Nagar Nigam Jaipur
>
> Subject: Permission for a one-ward trial of a complaint website, and the official ward file
>
> Dear Sir or Madam,
>
> I have built a website where citizens can report problems such as lights, garbage, drains and roads. The complaint goes to the ward's Parshad and worker. It is closed only when the citizen says the work is done.
>
> It is now a test version with made-up data. It does not use your name as an official service, and no real citizen has used it.
>
> I ask for:
>
> 1. Permission to try it in one ward, Ward [number], from [date] to [date].
> 2. Written permission to use the name of the Nagar Nigam on the website, only for this trial.
> 3. The official borders of all 150 wards as a GeoJSON file (EPSG:4326), with the gazette number and date.
> 4. The list of zones, and the official names of the Parshads.
> 5. The official list of complaint types and their time limits.
> 6. The name of one officer who can decide questions about citizens' data.
>
> How citizens' data is protected: phone numbers are stored in locked form, each Parshad sees only the own ward, every look by staff is recorded, and a citizen can ask for deletion.
>
> I would be glad to show it to you.
>
> [Name, address, phone, date, signature]

When the ward file arrives, follow `docs/WARDS.md`.

## 6. Let people talk to Neha

Neha was tried with a computer voice only. Real people speak differently.

**First, 5 minutes: say the 10 sentences once.** On `/dev/companies`, in "Your voice: the 10 test
sentences", press Record next to each sentence, read it, and press Stop. Each is saved at once; you
can listen, record again or remove it. If you said other words than the written ones (for example
"यार" or "भैया"), change the words under the recording to what you really said and press "Save
words", so the ears are not blamed for them. Then press "Compare now" at the bottom: it shows how many
words our ears (and Sarvam's, if you put in its key) get wrong in your real voice. These recordings
go only to the companies being compared, and stay until you remove them.

**Then the whole calls (owner's choice, 8 December 2026).** On `/talk-to-neha`, tick all three
boxes, press the microphone and file one complaint for each line below. Say the line, then answer
Neha's questions with the made-up details in brackets. Speak as you normally would on the phone.

| # | Say first | Then give (made up) |
|---|---|---|
| 1 | मेरी गली की स्ट्रीट लाइट तीन दिन से बंद है। | Ward 72, Raja Park, name "Test Ek", 6000030001 |
| 2 | हमारे मोहल्ले में कचरा नहीं उठ रहा, बहुत बदबू आ रही है। | Ward 44, Malviya Nagar, "Test Do", 6000030002 |
| 3 | Sewer line block ho gayi hai, paani road par aa raha hai. | Ward बहत्तर (say it in Hindi), "Test Teen", 6000030003 |
| 4 | सड़क पर बड़ा गड्ढा है, कल एक स्कूटर गिर गया। | Ward 44, near the temple, "Test Char", 6000030004 |
| 5 | Park mein ghaas bahut badh gayi hai aur jhoole toote hain. | Ward 72, "Test Paanch", 6000030005 |
| 6 | नल में गंदा पानी आ रहा है। | Ward 44, "Test Chhah", mobile number said digit by digit |
| 7 | Mere ghar ke saamne awaara kutte bahut hain. | Ward 72, "Test Saat", mobile number said in pairs ("साठ, शून्य …") |
| 8 | नाली ओवरफ्लो हो रही है, मच्छर बहुत हो गए हैं। | Ward 44, "Test Aath", 6000030008 |
| 9 | Street light ka pole tedha ho gaya hai, gir sakta hai. | Ward 72, "Test Nau", 6000030009 |
| 10 | Encroachment hai, dukaan wale ne footpath gher liya hai. | Ward 44, "Test Das", 6000030010 |

Then tell Claude "recordings done". Claude checks the voice lab check list (JNN-055) and counts the
wrongly heard words in your real voice (JNN-029).

1. Ask 10 people of different ages to file one made-up complaint each. Use no real names or numbers.
2. They tick all three boxes before the call.
3. On `/dev/voice-lab`, correct the words that Neha heard wrongly.
4. The main README explains how to count wrong words. At first: about 13 of 100 words were wrong with clear sound, and 17 of 100 with telephone sound.
