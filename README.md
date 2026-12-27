# RedFlag.hr

> **An offer-letter lie detector for students** — exposes fake recruiters, suspicious links, newly registered domains, and "pay-to-join" internship scams in seconds.

Built from scratch during **Syntax Hacks 2026**.

## Features

- **Hybrid Scam Detection (`analyzer.py` + `model.json`)**:
  - **ML Text Classifier (`train_model.py`)**: Pure-Python Multinomial Naive Bayes trained on **17,880 real job postings** (EMSCAD dataset) with stratified 80/20 evaluation and Laplace smoothing.
  - **Explainable Security Rules**: Detects upfront fee traps, OTP/sensitive data requests, zero-interview guarantees, urgency pressure, WhatsApp/Telegram redirects, free HR email domains, URL shorteners, raw IP links, and risky TLDs.
  - **Brand-Lookalike Detector**: Homoglyph normalization (`inf0sys` → `infosys`) + fuzzy similarity (`amazn` → `amazon`) + subdomain spoofing defense (`google.com.evil.net`).
  - **Live RDAP Domain Age Checks**: Queries public `rdap.org` records (zero API keys) to show domain age and flag newly registered domains (< 30 / < 180 days old).
- **Client-Side Screenshot OCR (`Tesseract.js`)**: Upload or drag-and-drop WhatsApp/email screenshots; text is extracted directly inside the browser (screenshots never leave the user's device).
- **Inline Clue Highlighting & Safe Reply**: Highlights matched red flags safely (XSS-free DOM rendering), displays found URLs as plain text (never clickable), and drafts a one-click polite verification reply.
- **Automated Scam-Reporting Agent (`reporter.py` + `POST /api/report`)**: Human-in-the-loop evidence dossier with unique Report ID, pre-filled college placement cell `mailto:` email, `cybercrime.gov.in` / `1930` complaint summary, domain abuse draft, and downloadable `.txt` dossier.

## Model Evaluation (EMSCAD Held-Out 20% Split)

Trained on **17,880 real postings** (`866` fraudulent / `17,014` legitimate; text-only fields, `MIN_WORD_COUNT = 3`, alphabetic tokens `3–20` chars):

| Metric | Value |
| :--- | :---: |
| Accuracy | 96.0% |
| Precision | 56.4% |
| Recall (scams caught) | 81.0% |
| F1-score | 66.5% |
| Model size (`model.json`) | ~649 KB |

**Honest limitations:** EMSCAD contains older formal job-board listings (2012–2014) and lacks newer Indian WhatsApp/UPI/₹ micro-scams, which is why RedFlag.hr pairs the ML score with explicit security rules, brand checks, and live RDAP registry lookups. English browser OCR may also misread currency symbols like `₹` (users can edit extracted text before re-scanning).

## Run Locally

1. Install Python 3.10+ and dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Start the server:
   ```bash
   python -m uvicorn main:app --reload
   ```
3. Open `http://127.0.0.1:8000` in your browser (or `http://127.0.0.1:8000/docs` for interactive API docs).
4. Run automated tests:
   ```bash
   python -m unittest test_analyzer.py -v
   ```
5. *(Optional)* Retrain `model.json`: place Kaggle's `fake_job_postings.csv` in the project root and run `python train_model.py`.

## Credits & Third-Party Tools

- **FastAPI** & **Uvicorn** — Python web server and API framework
- **Tesseract.js (v5)** — Client-side browser OCR for screenshot uploads
- **RDAP (`rdap.org`)** — Public domain registration age lookups
- **Google Fonts** (`DM Sans`, `JetBrains Mono`) — Typography
- **EMSCAD (`fake_job_postings.csv`)** — Public Kaggle dataset: *Real / Fake Job Posting Prediction* (`shivamb/real-or-fake-fake-jobposting-prediction`)
- AI coding assistance used for step-by-step guidance, debugging, and code review during the hackathon