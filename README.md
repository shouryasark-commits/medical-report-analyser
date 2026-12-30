# Medical Report Analyser

A Python and Streamlit web application that extracts, parses, and summarizes lab/medical report text into structured readings and plain-language highlights for faster review.

## Problem
Raw medical reports and lab PDFs are often dense, inconsistently formatted, and time-consuming to scan, making it easy for non-specialists to miss out-of-range values or trend context.

## Goal
Build a clean, reproducible Streamlit workflow that turns uploaded or pasted reports into organized tables and readable summaries while keeping privacy boundaries and disclaimers explicit.

## Key Features
- **Report Ingestion & Parsing:** Accepts text/document inputs and normalizes common lab metrics into structured views.
- **Reference-Range Highlighting:** Flags values outside expected intervals with clear visual cues.
- **Interactive Streamlit UI:** Provides filterable tables, summary cards, and exportable views.
- **Safety-First Framing:** Displays prominent non-diagnostic disclaimers and encourages clinician verification.

## Tech Stack
- **Language & UI:** Python, Streamlit
- **Data & Parsing:** Pandas, NumPy, regex / PDF-text utilities 
- **Hardware:** Standard workstation / laptop (no specialized IoT hardware required)

## Clean Code Structure
```text
medical-report-analyser/
├── app.py                  # Streamlit entry point & layout
├── src/
│   ├── parser.py           # Text extraction & metric normalization
│   ├── ranges.py           # Reference range definitions & checks
│   └── summarizer.py       # Summary formatting & report helpers
├── tests/                  # Unit tests for parsers & edge cases
├── docs/                   # Architecture diagrams & UI captures
├── requirements.txt
└── README.md

```
## Setup Steps

### 1. Clone the Repository

Clone the repository and navigate to the project directory:

```bash
git clone <https://github.com/shouryasark-commits/medical-report-analyser.git>
cd medical-report-analyser
```

### 2. Create and Activate a Virtual Environment

Create a virtual environment:

```bash
python -m venv .venv
```

**Windows:**
```bash
.venv\Scripts\activate
```

**macOS/Linux:**
```bash
source .venv/bin/activate
```

### 3. Install Dependencies

Install the required Python packages:

```bash
pip install -r requirements.txt
```

## How to Run

Start the Streamlit application:

```bash
streamlit run app.py
```

**Optional:** Configure environment variables in a local `.env` file if using external APIs.

> **Security Note:** Never commit API keys or sensitive credentials to GitHub.

## Edge Cases

- **Scanned / Image-Only PDFs:** Embedded-text extractors may return empty strings. Handle these cases using OCR fallback or provide explicit upload guidance.
- **Unit & Locale Mismatches:** Mixed units (e.g., mg/dL vs. mmol/L) or decimal commas can distort reference-range checks.
- **PHI / Privacy Exposure:** Uploaded medical reports may contain patient identifiers. Avoid persistent disk logging by default.
- **Malformed Tables:** Multi-line lab names or split rows may require fallback regex patterns or parsing heuristics.


## Visual / Output

### Streamlit User Interface:
<img width="953" height="416" alt="image" src="https://github.com/user-attachments/assets/a66064b9-4206-453c-a079-4688c9b559aa" />


### Parsed Table / Flagged Metrics View:
<img width="618" height="204" alt="image" src="https://github.com/user-attachments/assets/6e773c87-f016-4c19-bc82-efbe7aa9b533" />




## Results & Validation

- **Functional Check:** Verified extraction, reference-range flagging, and UI rendering across sample medical reports.

- **Consistency Check:** Compared automated metric extraction against manual spot-checks.
 

## Limitations

- **Not a Medical Device:** This application is intended for informational and educational purposes only. It cannot diagnose, treat, or replace professional clinical judgment.
- **Layout Variance:** Unstandardized hospital report templates and handwritten annotations may reduce extraction reliability.

## Future Improvements

- **Layout-Aware Parsing:** Implement layout-aware document parsing and strict unit-conversion tables to improve extraction accuracy.
- **Automated Regression Testing:** Expand automated regression fixtures to cover edge-case laboratory report formats.
- **Privacy Enhancements:** Introduce opt-in de-identification checks before downstream processing to improve patient data privacy.
