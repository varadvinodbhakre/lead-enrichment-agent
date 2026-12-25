# Lead Enrichment Agent

Takes company domains, crawls their public pages and outputs structured lead data.

## Setup
    python -m venv .venv
    source .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    playwright install chromium
    cp .env.example .env           # Windows: copy .env.example .env

Add your Groq API key to `.env`.

## Run
    python main.py                 # the three test domains
    python main.py example.org     # any domain

Results are written to `output.json`.

## How it works
1. `crawler.py`: Playwright renders the homepage and up to 5 relevant subpages.
2. `cleaner.py`: trafilatura keeps the main text; emails and LinkedIn links are collected by code.
3. `extractor.py`: Groq returns strict JSON matching the Pydantic schema. Emails and URLs not seen on the site are removed.
4. `main.py`: each domain is isolated, so one failure does not stop the run.

## Limitations
- No external search for missing LinkedIn URLs.
- Text is truncated to limit tokens, so details low on long pages can be missed.
- The confidence score is the model's own estimate.
