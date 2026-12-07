# job-feed-starter (practice repo for a hiring task)

A small Python job feed. `jobfeed/feed.py` cleans `data/jobs.json` (325 fictional posts) into a fresher-only feed,
and `app.py` serves it as `GET /jobs?city=Pune&q=analyst`. What broke and what changed: see `NOTES.md`.

## Run the tests
```
pip install -r requirements-dev.txt     # or just: pip install pytest  (API tests then skip)
pytest -q
```

## Run the API
```
pip install -r requirements.txt
uvicorn app:app --reload
```
- `GET /jobs?city=Pune&q=analyst`: JSON array, newest first. The count is in the `X-Total-Count` header.
- `city`: any case, and aliases work (`bangalore`, `gurgaon`, `delhi`). `q`: text in the job title, any case.
- `fresher_only=false` includes senior posts too (default `true`). Interactive docs at `/docs`.

## In Python
```python
from jobfeed.feed import load, search
search(load(), city="pune", role_contains="analyst")            # fresher posts, newest first
search(load(), city="Bengaluru", fresher_only=False)              # all levels
```

## Deploy
`render.yaml` is a Render Blueprint: on render.com choose **New > Blueprint** and pick this repo.
