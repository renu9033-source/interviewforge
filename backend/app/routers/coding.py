from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import DAILY_HINT_LIMIT
from app.database import get_db, user_by_email
from app.models import CodingProblem, CodingSubmission, HintUse, User
from app.services import llm
from app.services.code_runner import run_tests

router = APIRouter(prefix="/coding", tags=["coding"])


class ReviewIn(BaseModel):
    slug: str
    code: str


class SubmitIn(BaseModel):
    email: str
    slug: str
    code: str


class HintIn(BaseModel):
    email: str
    slug: str


def _problem(db: Session, slug: str) -> CodingProblem:
    problem = db.query(CodingProblem).filter_by(slug=slug).first()
    if problem is None:
        raise HTTPException(404, "Problem not found")
    return problem


@router.get("/problems")
def list_problems(email: str = "", db: Session = Depends(get_db)):
    user = db.query(User).filter_by(email=email.strip().lower()).first() if email else None
    best: dict[int, float] = {}
    solved: set[int] = set()
    if user:
        for sub in db.query(CodingSubmission).filter_by(user_id=user.id).all():
            best[sub.problem_id] = max(best.get(sub.problem_id, 0.0), sub.score)
            if sub.total and sub.passed == sub.total:
                solved.add(sub.problem_id)
    return [
        {
            "slug": p.slug, "title": p.title, "difficulty": p.difficulty, "topic": p.topic,
            "solved": p.id in solved, "best_score": best.get(p.id, 0.0),
        }
        for p in db.query(CodingProblem).order_by(CodingProblem.id).all()
    ]


@router.get("/problems/{slug}")
def get_problem(slug: str, db: Session = Depends(get_db)):
    p = _problem(db, slug)
    return {
        "slug": p.slug, "title": p.title, "difficulty": p.difficulty, "topic": p.topic,
        "statement": p.statement, "function_name": p.function_name, "starter_code": p.starter_code,
        "examples": [{"args": t["args"], "expected": t["expected"]} for t in p.tests[:2]],
        "hidden_tests": max(0, len(p.tests) - 2),
        "hint_count": len(p.hints),
    }


@router.post("/review")
def live_review(body: ReviewIn, db: Session = Depends(get_db)):
    """Live code review while typing. Does not score or save anything."""
    p = _problem(db, body.slug)
    if not body.code.strip():
        raise HTTPException(400, "Write some code first")
    return llm.review_code(p.title, p.statement, body.code, "not executed (live review)")


@router.post("/submit")
def submit_code(body: SubmitIn, db: Session = Depends(get_db)):
    user = user_by_email(db, body.email)
    p = _problem(db, body.slug)
    if not body.code.strip():
        raise HTTPException(400, "Write some code first")

    result = run_tests(body.code, p.function_name, p.tests)
    if result is None:
        result = {"passed": 0, "total": len(p.tests), "error": "Code execution is disabled on this server", "results": []}

    hints_used = db.query(HintUse).filter_by(user_id=user.id, problem_id=p.id).count()
    penalty = min(30, hints_used * 10)
    ratio = (result["passed"] / result["total"] * 100) if result["total"] else 0
    score = round(max(0.0, ratio - penalty), 1)

    summary = f"{result['passed']}/{result['total']} tests passed"
    if result["error"]:
        summary += f"; error: {result['error']}"
    review = llm.review_code(p.title, p.statement, body.code, summary)

    sub = CodingSubmission(
        user_id=user.id, problem_id=p.id, code=body.code, passed=result["passed"],
        total=result["total"], score=score, hints_used=hints_used, review=review, day=date.today(),
    )
    db.add(sub)
    db.commit()
    return {
        "passed": result["passed"],
        "total": result["total"],
        "results": result["results"],
        "error": result["error"],
        "score": score,
        "hint_penalty": penalty,
        "review": review,
    }


@router.post("/hint")
def get_hint(body: HintIn, db: Session = Depends(get_db)):
    """Hints draw from one shared daily allowance across every coding question."""
    user = user_by_email(db, body.email)
    p = _problem(db, body.slug)
    today = date.today()

    used_today = db.query(HintUse).filter(HintUse.user_id == user.id, HintUse.day == today).count()
    if used_today >= DAILY_HINT_LIMIT:
        raise HTTPException(429, f"Your daily allowance of {DAILY_HINT_LIMIT} hints is used up. It resets tomorrow.")

    used_here = db.query(HintUse).filter_by(user_id=user.id, problem_id=p.id).count()
    if used_here >= len(p.hints):
        return {"hint": None, "message": "No more hints for this problem.", "remaining_today": DAILY_HINT_LIMIT - used_today}

    db.add(HintUse(user_id=user.id, problem_id=p.id, day=today))
    db.commit()
    return {
        "hint": p.hints[used_here],
        "hint_number": used_here + 1,
        "remaining_today": DAILY_HINT_LIMIT - used_today - 1,
    }
