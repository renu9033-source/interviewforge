"""Run with: pytest -q   (throwaway SQLite database, offline scorer, no API keys needed)"""
import os

os.environ["DATABASE_URL"] = "sqlite:///./test_smoke.db"
os.environ["LLM_PROVIDER"] = "mock"
os.environ["CODE_EXECUTION_ENABLED"] = "true"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.services.match import match_resume  # noqa: E402

EMAIL = "asha@example.com"
GOOD_TWO_SUM = (
    "def two_sum(nums, target):\n"
    "    seen = {}\n"
    "    for i, n in enumerate(nums):\n"
    "        if target - n in seen:\n"
    "            return [seen[target - n], i]\n"
    "        seen[n] = i\n"
)


def test_coding_flow_and_dashboard():
    with TestClient(app) as client:
        assert client.post("/api/users/login", json={"name": "Asha", "email": EMAIL}).status_code == 200
        assert len(client.get(f"/api/coding/problems?email={EMAIL}").json()) >= 6

        res = client.post("/api/coding/submit", json={"email": EMAIL, "slug": "two-sum", "code": GOOD_TWO_SUM}).json()
        assert res["passed"] == res["total"] == 4 and res["score"] == 100

        hint = client.post("/api/coding/hint", json={"email": EMAIL, "slug": "two-sum"})
        assert hint.status_code == 200 and hint.json()["hint"]

        dash = client.get(f"/api/dashboard/{EMAIL}").json()
        assert dash["streak"] >= 1
        assert dash["hints"]["remaining_today"] == 4
        assert dash["problems_solved"] == 1
        assert "readiness" in dash and dash["readiness"]["coding_avg"] == 100

        board = client.get("/api/leaderboard").json()["rows"]
        assert board and board[0]["points"] > 0


def test_export_csv_has_header():
    with TestClient(app) as client:
        client.post("/api/users/login", json={"name": "Asha", "email": EMAIL})
        r = client.get(f"/api/export/{EMAIL}/csv")
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/csv")


def test_resume_must_be_pdf():
    with TestClient(app) as client:
        r = client.post(
            "/api/interview/start",
            data={"name": "Asha", "email": EMAIL, "role": "Backend", "job_description": "Python APIs", "num_questions": "3"},
            files={"resume": ("resume.pdf", b"not a pdf", "application/pdf")},
        )
        assert r.status_code == 400


def test_tfidf_match_prefers_overlapping_resume():
    resume = "Built Python FastAPI services with PostgreSQL and Docker. Trained scikit-learn models on sales data."
    jd = "Looking for a Python developer with FastAPI, PostgreSQL, Kubernetes and machine learning experience."
    result = match_resume(resume, jd)
    assert 0 < result["match_score"] <= 100
    assert "postgresql" in result["matched"] or "fastapi" in result["matched"]
    assert "kubernetes" in result["missing"]
