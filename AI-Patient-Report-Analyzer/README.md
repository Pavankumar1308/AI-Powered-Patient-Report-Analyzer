# AI-Powered Patient Report Analyzer
## 1. Project Overview

The AI-Powered Patient Report Analyzer is a full-stack web application that
takes a raw patient health report (lab results + clinical notes, pasted as
text) and automatically:

1. Extracts medical lab parameters and their values (e.g. Hemoglobin, WBC,
   Glucose, Cholesterol) using a custom **Named Entity Recognition (NER)**
   layer built for clinical text.
2. Compares each extracted value against standard medical reference ranges
   and flags it as **Normal / High / Low / Critical**.
3. Scans the free-text portion of the report for clinically significant
   **keywords** (e.g. "anemia", "infection", "malignant", "elevated").
4. Optionally runs general-purpose NER (via spaCy) to extract supporting
   entities like dates, person names, and quantities.
5. Generates a **preliminary, plain-language insight summary** describing
   the overall health picture suggested by the report.

This project was built as a portfolio piece to demonstrate applied NLP/NER,
backend API design (Flask), and frontend integration (HTML/CSS/JS).

> ⚠ **Disclaimer:** This tool is for educational/portfolio purposes only.
> It does **not** provide medical diagnoses and should never be used as a
> substitute for professional healthcare advice.

---

## 2. Tech Stack

| Layer            | Technology                                          |
|-------------------|------------------------------------------------------|
| Backend            | Python 3.10+, Flask                                  |
| NLP / NER          | spaCy (`en_core_web_sm`) + custom regex/rule-based clinical NER engine |
| Frontend            | HTML5, CSS3, Vanilla JavaScript (Fetch API)          |
| Data format          | JSON (REST API between frontend and backend)       |
| Deployment-ready     | Gunicorn-compatible Flask app, environment-based PORT config |

---

## 3. Project Architecture / Workflow

```
                ┌────────────────────┐
                │   User (Browser)    │
                └─────────┬───────────┘
                          │ pastes report text
                          ▼
                ┌────────────────────┐
                │  Frontend (HTML/JS) │
                │  index.html + script.js
                └─────────┬───────────┘
                          │ POST /api/analyze (JSON)
                          ▼
                ┌────────────────────┐
                │   Flask Backend      │
                │      app.py           │
                └─────────┬───────────┘
                          │ calls
                          ▼
                ┌────────────────────┐
                │  ReportAnalyzer       │
                │   analyzer.py          │
                │                        │
                │ 1. Regex/Rule-based    │
                │    clinical NER        │
                │    (lab values+units)  │
                │ 2. Keyword extraction  │
                │ 3. spaCy generic NER   │
                │    (optional)          │
                │ 4. Summary generation  │
                └─────────┬───────────┘
                          │ returns JSON
                          ▼
                ┌────────────────────┐
                │  Frontend renders:    │
                │  - Summary             │
                │  - Lab values table    │
                │  - Keyword findings    │
                │  - Detected entities   │
                └────────────────────┘
```

### End-to-end flow
1. User pastes a patient report (lab values + clinical notes) into the
   textarea on the web UI and clicks **Analyze Report**.
2. The frontend (`script.js`) sends a `POST` request to `/api/analyze`
   with the report text as JSON.
3. The Flask route in `app.py` passes the text to `ReportAnalyzer.analyze()`.
4. `analyzer.py` runs three extraction stages:
   - **Lab value extraction**: regex matches known lab parameter names
     followed by a numeric value, then classifies the value against
     `REFERENCE_RANGES`.
   - **Keyword extraction**: scans for clinically significant terms from a
     curated keyword list.
   - **Generic NER (optional)**: if spaCy and its English model are
     installed, extracts dates, person names, organizations, and
     quantities for additional context.
5. A natural-language **summary** is generated based on how many values are
   abnormal/critical and which keywords were found.
6. The structured JSON response is sent back to the frontend, which renders
   a results table, keyword list, and summary text.

---

## 4. Folder Structure

```
AI-Patient-Report-Analyzer/
│
├── backend/
│   ├── app.py              # Flask application & API routes
│   ├── analyzer.py         # Core NLP/NER engine (ReportAnalyzer class)
│   └── requirements.txt    # Python dependencies
│
├── frontend/
│   ├── templates/
│   │   └── index.html      # Main UI page
│   └── static/
│       ├── css/
│       │   └── style.css   # Styling
│       └── js/
│           └── script.js   # Frontend logic (fetch API calls)
│
├── sample_reports/
│   └── sample_report_1.txt # Example patient report for testing
│
└── README.md                # This documentation file
```

---



## 5. How the NER / NLP Logic Works (Key Talking Point for Interviews)

Since general-purpose NER models (like spaCy's default English model) are
**not trained on clinical/lab report vocabulary**, this project implements
a **custom domain-specific NER layer**:

1. A dictionary of ~25 common lab parameters (`REFERENCE_RANGES`) stores
   each parameter's normal range, unit, and critical thresholds.
2. A dynamically-built regex pattern matches any of these parameter names
   followed by a numeric value in the report text (case-insensitive).
3. Each matched value is classified as **Normal / High / Low / Critical**
   by comparing it against the reference range.
4. A separate keyword-matching layer flags clinically significant terms
   (e.g., "malignant", "infection", "elevated") using word-boundary regex
   to avoid partial-word false matches.
5. If spaCy is available, its pretrained NER model adds supporting context
   (dates, names, organizations) — demonstrating integration with an
   industry-standard NLP library alongside the custom rule-based system.

This hybrid approach (rule-based + ML-based NER) is a realistic and
commonly used pattern in healthcare NLP, since pure ML NER often
under-performs on highly specific domain vocabulary without fine-tuning.

---

## 6. Future Enhancements
- Fine-tune a transformer-based model (e.g. BioBERT / ClinicalBERT) for
  more accurate clinical NER.
- Add file upload support for PDF/scanned reports with OCR.
- Add user authentication and report history (links with the MedTrack
  healthcare project).
- Add data visualization (trend charts) for repeated patient reports over
  time.

---
