# AI Job Matching App

A full-stack undergraduate dissertation project by Sam Tran. It explores semantic job matching: compare a CV with current vacancies by meaning, rather than requiring exact keywords.

## What it does

- Accepts pasted CV text or a PDF, DOCX or TXT document (up to 10 MB).
- Extracts candidate search terms with spaCy and MiniLM embeddings.
- Retrieves UK vacancies from the Adzuna API.
- Uses Sentence Transformers and cosine similarity to rank jobs against CV excerpts.
- Shows a relevance score, skill alignment, a simple seniority heuristic, supporting CV excerpts and links to vacancies.

The scores are heuristics, not calibrated probabilities, hiring decisions or proof of candidate suitability. This is a research/portfolio prototype, not a production recruitment service.

## Architecture

React + Vite + Radix UI → FastAPI → spaCy query extraction → Adzuna job search → MiniLM embeddings and cosine similarity → ranked results and explanations.

Python 3.13 was used for the original backend environment. The frontend was tested with Node 22.22.0.

## Local setup

### Backend (PowerShell)

    cd backend
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    python -m nltk.downloader stopwords
    python -m spacy download en_core_web_sm

Get your own Adzuna credentials and set them for the current shell. Never commit real credentials (the .env.example files document the variables).

    $env:ADZUNA_APP_ID = "YOUR_APP_ID"
    $env:ADZUNA_APP_KEY = "YOUR_APP_KEY"
    python -m uvicorn main:app --host 127.0.0.1 --port 8000

The first embedding request may download the all-MiniLM-L6-v2 model; subsequent runs use its local cache. The API documentation is available locally at http://127.0.0.1:8000/docs.

### Frontend (second terminal)

    cd frontend
    npm ci
    npm run dev

Open http://localhost:5173. Use the paste box or file input. The default backend address is http://127.0.0.1:8000; VITE_API_BASE_URL can override it. The backend's local CORS allowlist intentionally restricts access to the default Vite origin.

## API

- GET / : health check.
- POST /match-real : JSON body with a cv string.
- POST /match-file : multipart form with a file field.

## Offline tests

After installing the backend dependencies:

    cd backend
    python -m unittest -v

Tests use synthetic input and mocked job listings/model output, not real CVs or the live API. They exercise the HTTP routes, input handling, credential checks and deterministic score ordering.

## Privacy and limitations

Use only synthetic or redacted CVs for public demonstrations. Full CV text is processed locally by the backend, but inferred search phrases are sent to Adzuna. There is no production authentication, data-retention policy, or deployment hardening. This repository intentionally excludes personal data, real credentials, datasets, dependencies, caches, and the original private history. Live integration needs valid credentials and network access.

The project uses pretrained embedding models and heuristics, so relevance depends on the vacancy pool and CV wording. Similarity is not a measure of fairness, ability or selection likelihood.

## Attribution

The existing MIT license and original CodedThemes copyright notice are preserved. Dependencies and model weights retain their own licenses.
