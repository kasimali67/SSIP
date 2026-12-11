# OCR evaluation, 2026-12-11

Run at 2026-12-11T05:03:13+00:00 on commit `97830f0`. 50 synthetic SPECIMEN cards (seed 2026): {'en': 17, 'hi': 17, 'gu': 16} by language, {'clean': 12, 'rotated': 14, 'blurred': 12, 'dark': 12} by condition. Fields: name, date of birth, gender, last 4 ID digits. Each card goes through the app's preprocessing (deskew + contrast) and structuring rules; no LLM is used for structuring.

These cards are clean renders with simple distortions, not phone photos of real documents, so the numbers show relative strengths, not field accuracy in the wild. Hindi and Gujarati card labels: TODO native review.

Tesseract language data installed on this machine: eng, osd. When `hin`/`guj` are missing, Tesseract loads only the languages it has, so the configured run reads Latin text only (names, dates and ID digits are printed in Latin script on these cards).

| Provider | Slice | Cards | Read | Name | DOB | Gender | ID last 4 | All 4 right | Wrong values not flagged | Median time |
|---|---|---|---|---|---|---|---|---|---|---|
| tesseract (eng+hin+guj requested) | all | 50 | 50 | 68% | 76% | 80% | 78% | 64% | 1 of 10 | 205 ms |
| tesseract (eng+hin+guj requested) | lang:en | 17 | 17 | 65% | 65% | 76% | 71% | 59% | 1 of 4 | 216 ms |
| tesseract (eng+hin+guj requested) | lang:hi | 17 | 17 | 71% | 76% | 76% | 76% | 65% | 0 of 3 | 205 ms |
| tesseract (eng+hin+guj requested) | lang:gu | 16 | 16 | 69% | 88% | 88% | 88% | 69% | 0 of 3 | 209 ms |
| tesseract (eng+hin+guj requested) | condition:clean | 12 | 12 | 100% | 100% | 100% | 100% | 100% | 0 of 0 | 213 ms |
| tesseract (eng+hin+guj requested) | condition:rotated | 14 | 14 | 7% | 21% | 36% | 29% | 7% | 1 of 7 | 156 ms |
| tesseract (eng+hin+guj requested) | condition:blurred | 12 | 12 | 75% | 92% | 92% | 92% | 58% | 0 of 3 | 206 ms |
| tesseract (eng+hin+guj requested) | condition:dark | 12 | 12 | 100% | 100% | 100% | 100% | 100% | 0 of 0 | 210 ms |
| tesseract (eng only) | all | 50 | 50 | 68% | 76% | 80% | 78% | 64% | 1 of 10 | 205 ms |
| tesseract (eng only) | lang:en | 17 | 17 | 65% | 65% | 76% | 71% | 59% | 1 of 4 | 210 ms |
| tesseract (eng only) | lang:hi | 17 | 17 | 71% | 76% | 76% | 76% | 65% | 0 of 3 | 199 ms |
| tesseract (eng only) | lang:gu | 16 | 16 | 69% | 88% | 88% | 88% | 69% | 0 of 3 | 204 ms |
| tesseract (eng only) | condition:clean | 12 | 12 | 100% | 100% | 100% | 100% | 100% | 0 of 0 | 207 ms |
| tesseract (eng only) | condition:rotated | 14 | 14 | 7% | 21% | 36% | 29% | 7% | 1 of 7 | 165 ms |
| tesseract (eng only) | condition:blurred | 12 | 12 | 75% | 92% | 92% | 92% | 58% | 0 of 3 | 206 ms |
| tesseract (eng only) | condition:dark | 12 | 12 | 100% | 100% | 100% | 100% | 100% | 0 of 0 | 209 ms |
| app chain via backend | all | 4 | 4 | 75% | 75% | 75% | 75% | 75% | 0 of 4 | 2939 ms |
| app chain via backend | lang:en | 2 | 2 | 50% | 50% | 50% | 50% | 50% | 0 of 4 | 3881 ms |
| app chain via backend | lang:hi | 1 | 1 | 100% | 100% | 100% | 100% | 100% | 0 of 0 | 2801 ms |
| app chain via backend | lang:gu | 1 | 1 | 100% | 100% | 100% | 100% | 100% | 0 of 0 | 3077 ms |
| app chain via backend | condition:clean | 1 | 1 | 100% | 100% | 100% | 100% | 100% | 0 of 0 | 2659 ms |
| app chain via backend | condition:rotated | 1 | 1 | 0% | 0% | 0% | 0% | 0% | 0 of 4 | 5104 ms |
| app chain via backend | condition:blurred | 1 | 1 | 100% | 100% | 100% | 100% | 100% | 0 of 0 | 2801 ms |
| app chain via backend | condition:dark | 1 | 1 | 100% | 100% | 100% | 100% | 100% | 0 of 0 | 3077 ms |

A card that could not be read counts as wrong on every field. "Wrong values not flagged" are wrong values shown without the "please check" marker (confidence at or above 0.75); a result from the demo fixture counts as flagged, because the app labels it as a sample.

Cards sent to the running backend (POST /api/ocr/extract):

- card-13: provider `demo_fixture` (demo fixture: sample shown, labelled)
- card-17: provider `tesseract`
- card-21: provider `tesseract`
- card-01: provider `tesseract`
