"""Tests for the tools. They run offline: the job API is replaced with fake data."""

import csv
import json

import pytest

from job_agent import tools


@pytest.fixture(autouse=True)
def temp_data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("JOB_AGENT_DATA_DIR", str(tmp_path / "output"))
    monkeypatch.setenv("JOB_AGENT_PROFILE", str(tmp_path / "profile.md"))
    return tmp_path


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self.payload


FAKE_JOBS = {
    "jobs": [
        {"title": "AI Trainer", "company_name": "LabelCo", "url": "https://x/1",
         "candidate_required_location": "Worldwide", "description": "<p>Review <b>AI</b> answers</p>"},
        {"title": "Inside Sales Representative", "company_name": "SellCo", "url": "https://x/2",
         "candidate_required_location": "Worldwide", "description": ""},
        {"title": "ML Intern", "company_name": "USOnly", "url": "https://x/3",
         "candidate_required_location": "USA", "description": ""},
        {"title": "Junior Prompt Engineer", "company_name": "PromptCo", "url": "https://x/4",
         "candidate_required_location": "APAC, India", "description": ""},
    ]
}


def test_search_filters_voice_roles_and_locations(monkeypatch):
    monkeypatch.setattr(tools.requests, "get", lambda *a, **k: FakeResponse(FAKE_JOBS))
    result = json.loads(tools.search_remote_jobs("ai"))
    titles = [job["title"] for job in result["jobs"]]
    assert titles == ["AI Trainer", "Junior Prompt Engineer"]
    assert result["jobs"][0]["description"] == "Review AI answers"


def test_search_respects_limit(monkeypatch):
    monkeypatch.setattr(tools.requests, "get", lambda *a, **k: FakeResponse(FAKE_JOBS))
    assert json.loads(tools.search_remote_jobs("ai", limit=1))["count"] == 1


def test_search_reports_network_errors(monkeypatch):
    def fail(*a, **k):
        raise tools.requests.ConnectionError("no internet")

    monkeypatch.setattr(tools.requests, "get", fail)
    assert "error" in json.loads(tools.search_remote_jobs("ai"))


def test_tracker_saves_and_skips_duplicates():
    assert "Saved" in tools.save_job_to_tracker("AI Trainer", "LabelCo", "https://x/1", 85, "Fits")
    assert "Already saved" in tools.save_job_to_tracker("AI Trainer", "LabelCo", "https://x/1", 85, "Fits")
    with (tools.data_dir() / "jobs_tracker.csv").open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 1 and rows[0]["match_score"] == "85"


def test_score_is_clamped():
    tools.save_job_to_tracker("A", "B", "https://x/9", 150, "r")
    with (tools.data_dir() / "jobs_tracker.csv").open(encoding="utf-8") as file:
        assert next(csv.DictReader(file))["match_score"] == "100"


def test_cover_letter_file_is_written():
    message = tools.save_cover_letter("Label Co!", "AI Trainer", "Dear team,\nHello.")
    path = tools.data_dir() / "cover_letters" / "label-co-ai-trainer.md"
    assert path.exists() and "Dear team" in path.read_text(encoding="utf-8")
    assert str(path) in message


def test_profile_missing_and_present(temp_data_dir):
    assert "No profile" in tools.read_my_profile()
    (temp_data_dir / "profile.md").write_text("I like AI", encoding="utf-8")
    assert tools.read_my_profile() == "I like AI"


def test_voice_role_detection():
    assert tools.is_voice_role("Customer Support Specialist")
    assert not tools.is_voice_role("Machine Learning Intern")
