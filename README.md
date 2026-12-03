# CollegeCompass Karnataka — Starter Project

A Flask + SQLite starter for a Karnataka engineering college predictor website.

## Important data note
The database rows seeded by `app.py` are **illustrative demo data only**. They are not real college records and must not be used for actual admission decisions. Replace them with verified, source-tagged college cutoff and fee data before presenting the website as an accurate predictor.

## Requirements
- Python 3.10+
- pip

## Run locally

### Windows
```bash
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

### macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open the local address printed in the terminal (usually `http://127.0.0.1:5000`).

## Current features
- Responsive home page
- Natural-language search parser for common city, branch, rank and budget terms
- Search filters and sorting
- Historical closing-rank comparison labels
- KCET vs management annual fee display
- SQLite database created automatically

## Next implementation steps
1. Add official source URL and data verification date fields.
2. Import verified cutoff and fee data from official sources.
3. Add separate cutoff rows by year, category, branch and counselling round.
4. Add college detail and compare pages.
5. Add tests and input validation before deployment.

## Database design note
For a serious predictor, use separate `colleges`, `branches`, `cutoffs`, `fees`, and `data_sources` tables. The starter keeps a simplified schema so it is easier to learn and run first.
