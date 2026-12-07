import copy
from pathlib import Path

from jobfeed.feed import dedupe, fresher_feed, is_fresher, load, min_years, search

JOBS = load(Path(__file__).resolve().parent.parent / "data" / "jobs.json")


def job(id, title="Data Analyst", city="Pune", experience="Fresher", posted_on="2026-11-10",
        company="Acme Labs", url=None):
    return {"id": id, "title": title, "company": company, "city": city, "experience": experience,
            "posted_on": posted_on, "url": url or f"https://jobs.example.com/{id}"}


# --- search() ---------------------------------------------------------------

def test_search_filters_city_and_role_newest_first():
    jobs = [
        job("1", posted_on="2026-11-01"),
        job("2", title="Backend Engineer", posted_on="2026-11-20"),      # wrong role
        job("3", city="Mumbai", posted_on="2026-11-21"),                  # wrong city
        job("4", experience="3-5 years", posted_on="2026-11-22"),        # not a fresher post
        job("5", city="PUNE", title="Senior Data Analyst", posted_on="2026-11-15"),
    ]
    assert [j["id"] for j in search(jobs, city="Pune", role_contains="analyst")] == ["5", "1"]


def test_search_city_and_role_ignore_case_and_aliases():
    assert search(JOBS, city="bangalore") == search(JOBS, city="BENGALURU") != []
    assert {j["city"] for j in search(JOBS, city=" gurgaon ")} == {"Gurugram"}
    assert search(JOBS, role_contains="ANALYST") == search(JOBS, role_contains="analyst") != []


def test_search_on_real_data_example():
    res = search(JOBS, city="Pune", role_contains="analyst")
    assert res
    assert all(j["city"] == "Pune" and "analyst" in j["title"].lower() and is_fresher(j) for j in res)
    dates = [j["posted_on"] for j in res]
    assert dates == sorted(dates, reverse=True)


def test_search_defaults_return_the_whole_fresher_feed_sorted():
    res = search(JOBS)
    assert sorted(j["id"] for j in res) == sorted(j["id"] for j in fresher_feed(JOBS))
    assert [j["posted_on"] for j in res] == sorted((j["posted_on"] for j in res), reverse=True)


def test_search_fresher_only_false_includes_senior_posts():
    res = search(JOBS, fresher_only=False)
    assert len(res) == 300                      # 325 posts minus 25 tracking-link copies
    assert any(not is_fresher(j) for j in res)


def test_search_blank_filters_mean_no_filter_and_no_match_is_empty():
    assert search(JOBS, city="", role_contains="  ") == search(JOBS)
    assert search(JOBS, city="Atlantis") == []
    assert search([], city="Pune") == []


def test_search_does_not_change_its_input():
    before = copy.deepcopy(JOBS)
    search(JOBS, city="bangalore", role_contains="intern", fresher_only=False)
    assert JOBS == before


# --- data problems the three starter tests do not cover -----------------------

def test_dedupe_keeps_different_posts_that_share_company_title_city():
    senior = job("1", experience="3-5 years")
    fresher = job("2", experience="Fresher")   # same company + title + city, different post
    assert len(dedupe([senior, fresher])) == 2
    assert [j["id"] for j in fresher_feed([senior, fresher])] == ["2"]


def test_fresher_feed_drops_the_25_tracking_link_copies():
    feed = fresher_feed(JOBS)
    assert len(feed) == 206
    assert not any("utm_" in j["url"] for j in feed)
    assert len({j["url"] for j in feed}) == len(feed)


def test_min_years_reads_words_not_word_fragments():
    assert min_years("0 to 1 year") == 0
    assert min_years("Freshers welcome") == 0
    assert min_years("Internship") == 0
    assert min_years("International sales, 2+ years") == 2
    assert min_years("") is None
