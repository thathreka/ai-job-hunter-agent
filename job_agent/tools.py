"""The agent's tools: plain Python functions Claude can call.

Each function does one small job and returns text (or JSON text) that Claude reads.
They are plain functions so they can be tested without calling the AI at all.
"""

from __future__ import annotations

import csv
import html
import json
import os
import re
from datetime import date
from pathlib import Path

import requests

REMOTIVE_API = "https://remotive.com/api/remote-jobs"

# Words in a job title that usually mean a talking / calling / selling role.
VOICE_ROLE_WORDS = [
    "sales", "telecall", "tele-call", "call center", "call centre", "customer support",
    "customer service", "customer success", "support agent", "support specialist",
    "account executive", "business development", "voice", "inside sales", "bdr", "sdr",
]

# Locations that an India-based candidate can apply from.
INDIA_FRIENDLY_LOCATIONS = ["worldwide", "anywhere", "india", "asia", "apac", "global"]

TRACKER_FIELDS = ["date_saved", "title", "company", "url", "match_score", "reason"]


def data_dir() -> Path:
    """Folder where the tracker and cover letters are saved (output/ by default)."""
    path = Path(os.environ.get("JOB_AGENT_DATA_DIR", "output"))
    path.mkdir(parents=True, exist_ok=True)
    return path


def profile_path() -> Path:
    return Path(os.environ.get("JOB_AGENT_PROFILE", "profile.md"))


def _strip_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def is_voice_role(title: str) -> bool:
    title = title.lower()
    return any(word in title for word in VOICE_ROLE_WORDS)


def is_india_friendly(location: str) -> bool:
    location = (location or "").lower()
    return location == "" or any(word in location for word in INDIA_FRIENDLY_LOCATIONS)


def search_remote_jobs(keyword: str, limit: int = 10) -> str:
    """Search live remote job listings that someone in India can apply for.

    Sales, calling and customer-support roles are removed automatically.

    Args:
        keyword: What to search for, e.g. "AI", "machine learning", "prompt", "data annotation", "python".
        limit: Maximum number of jobs to return (1 to 20).
    """
    limit = max(1, min(int(limit), 20))
    try:
        response = requests.get(
            REMOTIVE_API, params={"search": keyword, "limit": 100}, timeout=20
        )
        response.raise_for_status()
        raw_jobs = response.json().get("jobs", [])
    except (requests.RequestException, ValueError) as error:
        return json.dumps({"error": f"Job search failed: {error}"})

    jobs = []
    for job in raw_jobs:
        title = job.get("title", "")
        location = job.get("candidate_required_location", "")
        if is_voice_role(title) or not is_india_friendly(location):
            continue
        jobs.append(
            {
                "title": title,
                "company": job.get("company_name", ""),
                "url": job.get("url", ""),
                "location": location or "Not stated",
                "job_type": job.get("job_type", ""),
                "posted": (job.get("publication_date") or "")[:10],
                "salary": job.get("salary") or "Not stated",
                "description": _strip_html(job.get("description", ""))[:600],
            }
        )
        if len(jobs) >= limit:
            break

    return json.dumps({"keyword": keyword, "count": len(jobs), "jobs": jobs}, ensure_ascii=False)


def read_my_profile() -> str:
    """Read the job seeker's profile: skills, roles they want, roles to avoid and location."""
    path = profile_path()
    if not path.exists():
        return "No profile found. Ask the user to fill in profile.md."
    return path.read_text(encoding="utf-8")


def save_job_to_tracker(title: str, company: str, url: str, match_score: int, reason: str) -> str:
    """Save a good job to the tracker spreadsheet (jobs_tracker.csv). Duplicates are skipped.

    Args:
        title: The job title.
        company: The company name.
        url: The link to the job posting.
        match_score: How well the job fits the profile, from 0 (no fit) to 100 (perfect fit).
        reason: One or two sentences on why it fits or what is missing.
    """
    match_score = max(0, min(int(match_score), 100))
    tracker = data_dir() / "jobs_tracker.csv"
    is_new_file = not tracker.exists()

    if not is_new_file:
        with tracker.open(encoding="utf-8", newline="") as file:
            if any(row["url"] == url for row in csv.DictReader(file)):
                return f"Already saved: {title} at {company}"

    with tracker.open("a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=TRACKER_FIELDS)
        if is_new_file:
            writer.writeheader()
        writer.writerow(
            {
                "date_saved": date.today().isoformat(),
                "title": title,
                "company": company,
                "url": url,
                "match_score": match_score,
                "reason": reason,
            }
        )
    return f"Saved: {title} at {company} (score {match_score})"


def save_cover_letter(company: str, title: str, letter: str) -> str:
    """Save a cover letter for one job as a Markdown file in output/cover_letters/.

    Args:
        company: The company name.
        title: The job title.
        letter: The full cover letter text.
    """
    folder = data_dir() / "cover_letters"
    folder.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", f"{company}-{title}".lower()).strip("-")[:80] or "letter"
    path = folder / f"{slug}.md"
    path.write_text(f"# {title} at {company}\n\n{letter.strip()}\n", encoding="utf-8")
    return f"Cover letter saved to {path}"


ALL_TOOLS = [search_remote_jobs, read_my_profile, save_job_to_tracker, save_cover_letter]
