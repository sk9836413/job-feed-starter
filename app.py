"""HTTP API for the job feed: GET /jobs?city=Pune&q=analyst

Run locally:  uvicorn app:app --reload   then open http://127.0.0.1:8000/jobs?city=Pune&q=analyst
"""
from pathlib import Path

from fastapi import FastAPI, Query, Response
from fastapi.middleware.cors import CORSMiddleware

from jobfeed.feed import load, search

# The data is a static file, so read it once at startup, not on every request.
JOBS = load(Path(__file__).resolve().parent / "data" / "jobs.json")

app = FastAPI(title="Job feed API", version="1.0.0")
# Read-only public data, so any site may call it from the browser.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], expose_headers=["X-Total-Count"])


@app.get("/jobs")
def get_jobs(
    response: Response,
    city: str | None = Query(None, max_length=50, description="City, any case. Aliases work: bangalore, gurgaon, delhi"),
    q: str | None = Query(None, max_length=100, description="Text the job title must contain, any case"),
    fresher_only: bool = Query(True, description="Only posts open to 0-1 years of experience"),
):
    """Matching job posts as a JSON array, newest first. X-Total-Count has the number."""
    results = search(JOBS, city=city, role_contains=q, fresher_only=fresher_only)
    response.headers["X-Total-Count"] = str(len(results))
    return results


@app.get("/")
def index():
    return {"try": "/jobs?city=Pune&q=analyst", "docs": "/docs"}
