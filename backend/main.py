from fastapi import FastAPI, HTTPException
from functools import lru_cache
import os
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import numpy as np

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

from fastapi import UploadFile, File

import requests

import pdfplumber
from docx import Document
import io

from nltk.corpus import stopwords
import spacy 
import re

@lru_cache(maxsize=1)
def get_stop_words():
    return set(stopwords.words("english"))


@lru_cache(maxsize=1)
def get_nlp():
    return spacy.load("en_core_web_sm")


def adzuna_credentials():
    app_id = os.getenv("ADZUNA_APP_ID")
    app_key = os.getenv("ADZUNA_APP_KEY")
    if not app_id or not app_key:
        raise HTTPException(status_code=503, detail="Adzuna API credentials are not configured.")
    return app_id, app_key


def search_adzuna(query, results_per_page):
    app_id, app_key = adzuna_credentials()
    try:
        response = requests.get(
            "https://api.adzuna.com/v1/api/jobs/gb/search/1",
            params={
                "app_id": app_id,
                "app_key": app_key,
                "results_per_page": results_per_page,
                "what": query,
            },
            timeout=15,
        )
        response.raise_for_status()
        return response.json().get("results", [])
    except (requests.RequestException, ValueError):
        # Do not expose upstream URLs or credentials in client error messages.
        raise HTTPException(status_code=502, detail="Job listings are currently unavailable.") from None

#  create app 
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

#  load model 
@lru_cache(maxsize=1)
def get_model():
    # First use downloads model weights if not already cached.
    return SentenceTransformer("all-MiniLM-L6-v2")

# --------- schemas ---------

class RealMatchRequest(BaseModel):
    cv: str

class Job(BaseModel):
    title: str
    description: str

class MultiMatchRequest(BaseModel):
    cv: str
    jobs: List[Job]

# --------- routes ---------

def get_cv_embedding(cv_text: str):
    # split into chunks 
    parts = [p.strip() for p in cv_text.split("\n") if p.strip()]

    # if CV is one block then just leave it
    if len(parts) == 0:
        parts = [cv_text]

    embeddings = get_model().encode(parts)

    # take average
    return np.mean(embeddings, axis=0)

def get_job_embedding(job_text: str):
    parts = [p.strip() for p in job_text.split(".") if p.strip()]
    embeddings = get_model().encode(parts)
    return np.mean(embeddings, axis=0)

def fetch_jobs(query):
    data = {"results": search_adzuna(query, 10)}

    jobs = []

    for job in data.get("results", []):
        jobs.append({
            "title": job.get("title"),
            "description": job.get("description"),
            "company": job.get("company", {}).get("display_name"), 
            "location": job.get("location", {}).get("display_name"),
            "url": job.get("redirect_url") 
        })

    return jobs

def clean_cv_text(text: str):
    words = text.lower().split()
    cleaned = [w for w in words if w not in get_stop_words() and len(w) > 3]
    return " ".join(cleaned)


def infer_query_from_cv(cv_text: str):
    normalized_text = cv_text.replace('\n', '. ')
    doc = get_nlp()(normalized_text)
    
    candidates = []
    FORBIDDEN = {
        "experience", "summary", "skills", "education", "university", 
        "management", "professional", "personal", "history", "information",
        "work", "history", "profile", "contact", "email"
    }
    
    for chunk in doc.noun_chunks:
        if chunk.root.ent_type_ in ("GPE", "PERSON", "FAC"):
            continue
            
        clean_phrase = re.sub(r'[^a-zA-Z0-9 ]', '', chunk.text.lower()).strip()
        
        if clean_phrase not in FORBIDDEN and len(clean_phrase) > 3:
            if chunk.root.pos_ in ("NOUN", "PROPN"):
                candidates.append(clean_phrase)

    if not candidates:
        return "general staff"

    cv_vec = get_cv_embedding(cv_text)
    candidate_embeddings = get_model().encode(candidates)
    scores = cosine_similarity([cv_vec], candidate_embeddings)[0]
    
    scored_candidates = sorted(zip(candidates, scores), key=lambda x: x[1], reverse=True)

    final_query_parts = []
    for phrase, score in scored_candidates:
        if not any(phrase in existing for existing in final_query_parts):
            final_query_parts.append(phrase)
        if len(final_query_parts) >= 2: 
            break

    return " ".join(final_query_parts)

# --------- FILE TEXT EXTRACTION ---------

def extract_text(filename, content):
    try:
        if filename.lower().endswith(".pdf"):
            with pdfplumber.open(io.BytesIO(content)) as pdf:
                text = "\n".join(page.extract_text() or "" for page in pdf.pages)
                return text.strip()

        elif filename.lower().endswith(".docx"):
            doc = Document(io.BytesIO(content))
            return "\n".join([p.text for p in doc.paragraphs]).strip()

        elif filename.lower().endswith(".txt"):
            return content.decode("utf-8").strip()

    except Exception:
        return ""

    return ""

# --------- CORE LOGIC ---------

def match_real_logic(cv_text: str):
    query = infer_query_from_cv(cv_text)
    
    def fetch_with_retry(search_query):
        return search_adzuna(search_query, 30)

    job_data = fetch_with_retry(query)
    debug_msg = f"Search for '{query}' found {len(job_data)} jobs."

    if not job_data and " " in query:
        fallback_query = query.split()[0]
        job_data = fetch_with_retry(fallback_query)
        debug_msg = f"No results for '{query}'. Fallback to '{fallback_query}' found {len(job_data)} jobs."

    if not job_data:
        return {"results": [], "query_used": query, "debug": debug_msg}

    
    cv_chunks = [p.strip() for p in cv_text.split("\n") if len(p.strip()) > 15]
    if not cv_chunks: cv_chunks = [cv_text]
    cv_chunk_embeddings = get_model().encode(cv_chunks)

    
    user_low = cv_text.lower()
    is_junior_cv = any(w in user_low for w in ["junior", "graduate", "intern", "undergraduate"])
    is_senior_cv = any(w in user_low for w in ["senior", "lead", "principal", "manager", "architect"])

    results = []
    for job in job_data:
        job_desc = job.get("description") or ""
        job_title = (job.get("title") or "").lower()
        job_vec = get_model().encode([job_desc])[0]

        # matching skills
        chunk_similarities = cosine_similarity(cv_chunk_embeddings, [job_vec]).flatten()
        top_n = min(3, len(cv_chunks))
        top_indices = chunk_similarities.argsort()[-top_n:][::-1]
        skill_score = np.mean(chunk_similarities[top_indices])

        # check seniority 
        is_senior_job = any(w in job_title for w in ["senior", "lead", "principal", "head", "manager"])
        is_junior_job = any(w in job_title for w in ["junior", "graduate", "intern", "entry"])
        
        seniority_multiplier = 1.0
        if is_junior_cv and is_senior_job: seniority_multiplier = 0.4
        elif is_senior_cv and is_junior_job: seniority_multiplier = 0.7

        
        final_score = float(skill_score * seniority_multiplier)

        if final_score > 0.22: 
            results.append({
                "title": job.get("title"),
                "company": job.get("company", {}).get("display_name"),
                "score": final_score,
                "location": job.get("location", {}).get("display_name"),
                "url": job.get("redirect_url"),
                "description": job_desc,
                "top_chunks": [cv_chunks[i] for i in top_indices if chunk_similarities[i] > 0.15],
                
                "match_reasons": {
                    "skill_alignment": round(skill_score * 100),
                    "seniority_fit": "Match" if seniority_multiplier == 1.0 else "Mismatch"
                }
            })

    results.sort(key=lambda x: x["score"], reverse=True)
    return {
        "results": results[:10], 
        "query_used": query, 
        "debug": debug_msg
    }
# --------- ROUTES ---------

@app.post("/match-file")
async def match_file(file: UploadFile = File(...)):
    content = await file.read(10 * 1024 * 1024 + 1)
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="CV exceeds 10 MB.")

    text = extract_text(file.filename or "", content)
    if not text:
        return {"results": [], "error": "Could not extract text from file"}

    return match_real_logic(text)   

@app.get("/")
def read_root():
    return {"message": "Backend is running"}


@app.post("/match-real")
def match_real(req: RealMatchRequest):
    if not req.cv.strip():
        raise HTTPException(status_code=422, detail="CV text is required.")
    return match_real_logic(req.cv)
