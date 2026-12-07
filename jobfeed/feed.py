"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json, re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}

# Query params that only say where a click came from, not which post it is.
TRACKING_PARAMS = {"ref", "fbclid", "gclid"}

def load(path="data/jobs.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def normalize_city(city):
    c = " ".join((city or "").split())          # trim + collapse inner spaces
    return CITY_ALIASES.get(c.lower(), c.title())  # alias lookup is case-insensitive

def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    e = (experience or "").lower()
    if re.search(r"\bfreshers?\b|\bintern(ship)?s?\b", e):
        return 0
    nums = re.findall(r"\d+", e)
    return min(int(n) for n in nums) if nums else None  # "1-3 years" -> 1, not 3

def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job["experience"])
    return y is not None and y <= 1

def canonical_url(url):
    """Same link without tracking params (utm_*, ref, ...), fragment or case in the host."""
    if not url:
        return ""
    p = urlsplit(url.strip())
    query = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in TRACKING_PARAMS]
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"), urlencode(query), ""))

def _post_key(job):
    return (" ".join(job["company"].split()).lower(),
            " ".join(job["title"].split()).lower(),
            normalize_city(job["city"]).lower(),
            canonical_url(job.get("url")))

def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city, and the same link
    once tracking params are stripped). Case and spacing are ignored. Keeps the first copy.

    The link is part of the key because company + title + city alone merges different
    posts: data/jobs.json has 56 such groups (e.g. J005 'Fresher' and J024 '3-5 years').
    """
    seen, out = set(), []
    for j in jobs:
        k = _post_key(j)
        if k not in seen:
            seen.add(k)
            out.append(j)
    return out

def fresher_feed(jobs):
    # Filter before dedupe, so a fresher post is never dropped as a "copy" of a senior one.
    return [dict(j, city=normalize_city(j["city"])) for j in dedupe([j for j in jobs if is_fresher(j)])]

def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Cleaned (deduped, city-normalized) posts that match, newest first.

    city:          matched after normalizing, so "pune", "PUNE" and "Pune" are the same
                   and "bangalore" finds Bengaluru. None/blank = any city.
    role_contains: case-insensitive text the title must contain. None/blank = any role.
    fresher_only:  True (default) keeps only posts open to 0-1 years of experience.
    """
    if fresher_only:
        pool = fresher_feed(jobs)
    else:
        pool = [dict(j, city=normalize_city(j["city"])) for j in dedupe(jobs)]
    if city and city.strip():
        want = normalize_city(city).lower()
        pool = [j for j in pool if j["city"].lower() == want]
    if role_contains and role_contains.strip():
        q = " ".join(role_contains.split()).lower()
        pool = [j for j in pool if q in " ".join(j["title"].split()).lower()]
    # posted_on is ISO (YYYY-MM-DD), so string order is date order. Stable sort keeps
    # the feed's original order for posts from the same day.
    return sorted(pool, key=lambda j: j["posted_on"], reverse=True)
