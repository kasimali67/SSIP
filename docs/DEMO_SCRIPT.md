# EnigmaDoc demo script

## Round 1 (5 minutes)

Rehearsed on 2026-12-11 with `backend/scripts/demo_rehearsal.py`, after the saved answers were
re-recorded from the official pages: every step below passed online and with the AI providers
switched off. Machine time for the whole story was 29.0 s online and 20.0 s offline
(`docs/screenshots/demo/online/rehearsal.json`, `.../offline/rehearsal.json`), so the 5 minutes
are almost all talking. Step screenshots: `docs/screenshots/demo/online/`. Online, Gemini
vision did not answer; in both runs Tesseract read the SPECIMEN card correctly; the answers came from Groq
online and from the saved answers offline.

### The day before
1. Run `powershell -ExecutionPolicy Bypass -File scripts\start-demo.ps1 -Rebuild` once **with internet**. The first start downloads the language model (240 MB on disk) into `backend/data/models/`. After that the demo also works offline.
2. Check the printed report: `Saved answers : 9`, `Knowledge chunks : 387`.
3. Open http://localhost:3000, go through the story once, then press **Reset demo** at the bottom of any page.
4. Stop with `scripts\stop-demo.ps1`.

### Just before you present
- With internet: `powershell -ExecutionPolicy Bypass -File scripts\start-demo.ps1 -Restart`
- If Gemini is rate-limited that day (answers show the "backup service" tag, see "If something fails"): add `-GroqFirst`.
- No internet, or the network is unreliable: add `-Offline`. Answers then come from the saved demo answers, and the app says so on each answer.
- Use a phone-sized browser window (F12 → device toolbar → 390 px), or the real desktop layout if the projector is large. Text size: **A+** in the header if the room is big.
- Press **Reset demo** so the story starts at the language picker.

### The story (clicks and what to say)

| Time | Click | Say |
|---|---|---|
| 0:00–0:30 | The language picker opens. Tap **ગુજરાતી**, then **આગળ વધો**. | "Many citizens in Gujarat are more comfortable in Gujarati or Hindi than English. The first thing EnigmaDoc asks is your language, and every screen follows it." |
| 0:30–0:50 | Home page. Point at the yellow band at the top. | "This is a proof of concept. The band on every screen says it: a demo, not a government website, no money is charged. All data you will see is specimen data." |
| 0:50–1:50 | **સેવાઓ** → **રેશન કાર્ડ**. In the chat on the right (below on a phone) tap **નમૂના દસ્તાવેજથી અજમાવો** (Try with a sample document). | "A citizen photographs an ID card. We use a SPECIMEN card made for this demo. The app reads the name, date of birth and the last 4 digits of the ID number. Only the last 4 digits are ever shown. Each field has a confidence: a yellow field means 'please check this'." |
| | Tap **પુષ્ટિ કરો** (Confirm). | "The citizen confirms or corrects the fields, and they are filled into the application form automatically." |
| 1:50–2:20 | In the record-check card type any 6 digits, tap **મેળનું અનુકરણ (ડેમો)** (Simulate match). | "Next, the details are checked against official records. Real DigiLocker access needs government partner registration, so this is a sandbox with sample records, and it is labelled as one." |
| 2:20–2:50 | Tap **દસ્તાવેજ યાદી જુઓ** (See document checklist). Tick **રહેઠાણનો પુરાવો** (Proof of residence). Point at Print, WhatsApp and the link to the official page. | "Before going to the office, the citizen gets a checklist of what to carry, in their language, taken from the official page that is linked at the bottom. Ticks stay on the phone. They can print it or send it on WhatsApp to a family member." |
| 2:50–3:20 | Header: **પ્રશ્ન પૂછો** (Ask a question). Tap the chip **રેશન કાર્ડ માટે કયા દસ્તાવેજ જોઈએ?** | "Now questions. The answer comes only from the official procedure text we hold, in Gujarati, and the chips at the bottom show exactly which documents it used." |
| 3:20–3:45 | Language pill (top right) → **हिन्दी**. Tap the chip **नया राशन कार्ड बनने में कितना समय लगता है?** | "Same app in Hindi. The source page is in Gujarati; the answer still comes in Hindi, with the page linked." |
| 3:45–4:10 | Language pill → **English**. Tap the chip **What is the fee for a new ration card?** Tap **Read aloud** if the laptop has a voice. | "And English: the fee by card category, straight from the Collectorate page. Read aloud helps citizens who find reading hard." |
| 4:10–4:35 | Type `Who won the cricket world cup in 2011?` and press Enter. | "When the official rules do not contain the answer, EnigmaDoc says so instead of guessing. That matters more for a government service than a clever answer." |
| 4:35–5:00 | Scroll to the footer. | "What you saw: document reading, answers in three languages from official text with sources, a checklist, and honest labels for everything that is a sandbox. Round 2 adds an eligibility helper, PDF pre-fill, an application tracker, voice in Indian languages and measured accuracy." |

Note: since Phase 7 (2026-12-11) the answers come from 14 official public pages. The ration-card page is the Ahmedabad Collectorate's procedure (apply to the taluka Mamlatdar); other districts may differ. Say so if asked.

Do not tap the Hindi fee chip (**नए राशन कार्ड की फ़ीस कितनी है?**). Its recorded answer called the Antyodaya category by a wrong Hindi word (it means "excessive", not "अंत्योदय"), so that saved answer was removed on 2026-12-17 rather than edited by hand. Offline, this chip now shows the "could not answer" card. Online, the model may make the same mistake again. The story uses the Hindi *time* chip and the English fee chip, so it does not need this one. If someone asks about the fee in Hindi, show the English fee answer: the figures (₹5 / free / ₹10 / ₹20) match the official page.

### If something fails

| What you see | What to do | What to say |
|---|---|---|
| An answer shows the grey tag **"Answered by the backup service"** | Nothing; carry on. | "The main AI service is busy, so the backup service answered. That is the fallback chain working." |
| Answers take more than about 10 s, or most answers use the backup | After the talk, restart with `-GroqFirst` (Groq first, Gemini second). | — |
| A card "The assistant could not answer right now…" with **Retry** | Press Retry once. If it repeats: `scripts\start-demo.ps1 -Offline -Restart` (about 20 s), then continue. | "The internet here is unreliable, so I am switching to the saved answers. The app labels each one as a saved demo result." |
| Answers show **"Saved demo result"** | Nothing; this is expected with `-Offline` or when every provider is down. | "This answer was recorded live earlier and is replayed because the AI service is unreachable. The app never hides that." |
| Offline: a typed question returns an error | Use the chips. Only 8 of the 9 chip questions have saved answers (not the Hindi fee chip); the cricket question works without any AI. | — |
| The document read gives a wrong or empty field | Correct it in the field (it is editable), then Confirm. | "This is why every field shows its confidence and the citizen confirms it." |
| The document read shows "Specimen details (demo): your photo could not be read right now." | Carry on: every reader failed and the built-in demo result was used. | "All readers failed, so the app shows the built-in demo result, and says so." |
| Anything looks stuck | Reload the page, or press **Reset demo** in the footer. | — |
| The servers do not start | `scripts\stop-demo.ps1`, then `scripts\start-demo.ps1 -Restart`. Logs: `.tmp\demo-backend.log`, `.tmp\demo-frontend.log`. Backup: show the screenshots in `docs/screenshots/demo/online/`. | — |

### Likely faculty questions (short, honest answers)

1. **What is real and what is sandbox?**
   - Real: document reading (Gemini vision, with local Tesseract as backup), answers from the stored procedure text with sources, the three languages, the checklist, read aloud and voice input in the browser.
   - Sandbox: the record check (DigiLocker needs government partner registration) and the payment and receipt pages (no money moves).
   - The knowledge base is real: 14 official public pages (UIDAI, Income Tax e-Filing, Election Commission, National Scholarship Portal, Ahmedabad Collectorate), fetched once on 10-11 Dec 2026 and cleaned to text. Every answer links the page it used. Topics with no usable official page (for example other caste categories) are left out rather than guessed.
   - All personal data is specimen data.
2. **Which models, and why?**
   - Answers: Google Gemini (`gemini-3.8-flash`, retrying on `gemini-3.5-flash`), then Groq (`openai/gpt-oss-120b`), then saved answers. Free tiers, fast, multilingual, and the chain means one outage does not stop the service. On 2026-12-10 Gemini's free tier returned "429 too many requests" after a few calls and Groq answered; the app showed that each time.
   - Search: a multilingual embedding model (`paraphrase-multilingual-MiniLM-L12-v2`) that runs on the laptop. A Gujarati question finds the right English rule without translation, and it works offline. A keyword step that knows each service's name in English, Hindi and Gujarati is blended in, so a Hindi question about a Gujarati-only page still finds it ("blended retrieval").
   - Document reading: Gemini vision, then Tesseract.
3. **What about privacy?**
   - The app shows only the last 4 digits of an ID number. When the text AI structures what Tesseract read, ID numbers are replaced by [ID] first. Gemini vision does see the whole photo.
   - The photo is not stored. The log keeps only confidence values and which reader was used, never the question text or the document.
   - Read details stay in the browser tab (session storage) and disappear when it closes.
   - When online, the photo is sent to Google's Gemini service to be read. A production version would need a data-processing agreement, or an on-device or India-hosted reader.
   - No real person's data was used.
4. **How is the grant money used?** *[Fill in from the sanction letter before the review; no figures are stored in this repository.]* Honest current state: round 1 runs entirely on free tiers and on the laptop. Nothing has been spent on APIs so far.
5. **What comes in round 2?**
   - Eligibility helper, answer feedback, PDF pre-fill of a specimen form, an application tracker, an installable app that works offline, streaming answers, Sarvam voice in Indian languages, Supabase login and database, and an Impact page with measured results.
   - More official sources (other districts, state portals) and a native-speaker review of all Hindi and Gujarati text.
   - Setup steps: `docs/ROUND2_SETUP.md`.
6. **How accurate is it?** (measured 2026-12-11; files in `backend/eval/results/`)
   - Search, 103 questions (37 English, 33 Hindi, 33 Gujarati; 15 deliberately unanswerable): the right official page is in the top 5 for 89.8% of the answerable questions (English 96.9%, Hindi 92.9%, Gujarati 78.6%) and first for 81.8%. Search by meaning alone: 84.1% in the top 5, so the keyword blend helps.
   - Full answers, a sample of 18 questions (free API limits allow about 20 calls per test): the key fact was in the answer for 13 of 15 answerable questions, and all 3 unanswerable questions got "not in the official pages". Median answer time about 1.1 s.
   - Document reading, 50 synthetic SPECIMEN cards with Tesseract: all four fields right on 88% of cards; blurred photos are the weak case (58.3%). Gemini vision was not available during that run, so there is no Gemini figure.
   - Weak spots we say openly: Gujarati questions, unanswerable questions that still reach the AI (it must decline them), and the cards are computer images, not phone photos. The Hindi and Gujarati test questions still need a native speaker's review.

## Round 2 (5 minutes, `-Preset round2`)

Start with `powershell -ExecutionPolicy Bypass -File scripts\start-demo.ps1 -Preset round2 -GroqFirst -Restart` (the first start after switching presets rebuilds the frontend, about a minute). The demo banner and specimen data rules are the same as in round 1. Not rehearsed with a script; walk through it once before presenting.

| Time | Click | Say |
|---|---|---|
| 0:00–0:40 | Home → **More help** → **What can I apply for?** Answer the 5 questions (for example: 18-59, Gujarat, has Aadhaar, no PAN). | "Round 2 starts before the application: a short eligibility helper. Every result cites the official page its rule comes from, and it never decides for the office." |
| 0:40–1:30 | Ask a question on the **Ask** page; the answer appears word by word. Tap **Useful** under it. | "Answers now stream as they are written, and citizens can rate them. A rating stores only thumbs up or down, the language and the cited pages, never the question." |
| 1:30–2:30 | Ration card service → sample document → Confirm → fee (sandbox) → acknowledgement page → **Practice form (PDF)**. | "The confirmed details are filled into a one-page practice form marked SPECIMEN. Gujarati and Hindi values are left blank for handwriting rather than printed wrongly." |
| 2:30–3:15 | Header → **Track application** (My applications). Mark "Documents ready". | "After applying, the citizen ticks their own steps. EnigmaDoc cannot see the office's status and says so; everything stays on the phone." |
| 3:15–4:30 | Footer → **How well it works** (Impact page). | "This page shows measured results only, each with its date and size: search accuracy per language, the live-answer sample, document reading per photo condition, and how data is protected. Where we are weak, for example Gujarati search and blurred photos, it shows that too." |
| 4:30–5:00 | Footer → **Install app** (if offered by the browser). | "It installs like an app and opens offline. Sarvam voice and Supabase login are built and tested with mocked calls; they switch on with the full profile in `docs/ROUND2_SETUP.md`." |

Do not claim live Sarvam voice or Supabase login on stage unless the full profile is configured and checked that day.
