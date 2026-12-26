"""Streaks, badges, weekly leaderboard, and skill-gap analysis."""
from collections import defaultdict
from datetime import date, timedelta

from app.config import DAILY_HINT_LIMIT
from app.services.readiness import readiness_summary
from app.models import CodingProblem, CodingSubmission, HintUse, InterviewAnswer, InterviewSession, User

INTERVIEW_ADVICE = {
    "content": "Answers lack depth. Name the tools you used, the trade-offs you weighed, and one measurable result.",
    "clarity": "Structure answers as situation, action, result. Keep sentences short and say the conclusion first.",
    "confidence": "Cut hedges like 'I think' and 'maybe', and replace 'um' with a short silent pause.",
}


def activity_days(db, user_id: int) -> set[date]:
    days = {d for (d,) in db.query(CodingSubmission.day).filter(CodingSubmission.user_id == user_id).all()}
    days |= {
        d for (d,) in db.query(InterviewAnswer.day)
        .join(InterviewSession, InterviewAnswer.session_id == InterviewSession.id)
        .filter(InterviewSession.user_id == user_id).all()
    }
    return days


def current_streak(days: set[date], today: date) -> int:
    cursor = today if today in days else today - timedelta(days=1)
    streak = 0
    while cursor in days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def longest_streak(days: set[date]) -> int:
    best = run = 0
    prev = None
    for d in sorted(days):
        run = run + 1 if prev and d - prev == timedelta(days=1) else 1
        best = max(best, run)
        prev = d
    return best


def skill_gap(db, user_id: int) -> dict:
    rows = (
        db.query(CodingSubmission, CodingProblem)
        .join(CodingProblem, CodingSubmission.problem_id == CodingProblem.id)
        .filter(CodingSubmission.user_id == user_id).all()
    )
    attempted: dict[str, set] = defaultdict(set)
    solved_by_topic: dict[str, set] = defaultdict(set)
    solved_ids: set = set()
    for sub, prob in rows:
        attempted[prob.topic].add(prob.id)
        if sub.total and sub.passed == sub.total:
            solved_by_topic[prob.topic].add(prob.id)
            solved_ids.add(prob.id)

    topics = [
        {
            "topic": t,
            "attempted": len(attempted[t]),
            "solved": len(solved_by_topic[t]),
            "rate": round(len(solved_by_topic[t]) / len(attempted[t]) * 100),
        }
        for t in attempted
    ]
    topics.sort(key=lambda x: x["rate"])
    weak = {t["topic"] for t in topics[:2] if t["rate"] < 100}

    candidates = [p for p in db.query(CodingProblem).order_by(CodingProblem.id).all() if p.id not in solved_ids]
    picks = [p for p in candidates if p.topic in weak] or candidates
    recommendations = [
        {"slug": p.slug, "title": p.title, "topic": p.topic, "difficulty": p.difficulty} for p in picks[:3]
    ]

    interview_weakness = None
    answers = (
        db.query(InterviewAnswer)
        .join(InterviewSession, InterviewAnswer.session_id == InterviewSession.id)
        .filter(InterviewSession.user_id == user_id).all()
    )
    if answers:
        averages = {
            "content": sum(a.content for a in answers) / len(answers),
            "clarity": sum(a.clarity for a in answers) / len(answers),
            "confidence": sum(a.confidence for a in answers) / len(answers),
        }
        weakest = min(averages, key=averages.get)
        if averages[weakest] < 6:
            interview_weakness = {
                "dimension": weakest,
                "average": round(averages[weakest], 1),
                "advice": INTERVIEW_ADVICE[weakest],
            }
    return {"topics": topics, "recommendations": recommendations, "interview_weakness": interview_weakness}


def weekly_leaderboard(db) -> list[dict]:
    cutoff = date.today() - timedelta(days=6)
    rows = (
        db.query(CodingSubmission, User)
        .join(User, CodingSubmission.user_id == User.id)
        .filter(CodingSubmission.day >= cutoff).all()
    )
    best: dict = {}  # (user_id, problem_id) -> (best score, solved?, user)
    for sub, user in rows:
        key = (user.id, sub.problem_id)
        solved = bool(sub.total) and sub.passed == sub.total
        if key not in best or sub.score > best[key][0]:
            best[key] = (sub.score, solved, user)

    totals: dict = defaultdict(lambda: {"points": 0.0, "solved": 0, "name": ""})
    for (uid, _), (score, solved, user) in best.items():
        entry = totals[uid]
        entry["points"] += score
        entry["solved"] += int(solved)
        entry["name"] = user.name

    ranked = sorted(totals.items(), key=lambda kv: kv[1]["points"], reverse=True)[:20]
    return [
        {"rank": i + 1, "user_id": uid, "name": v["name"], "points": round(v["points"], 1), "solved": v["solved"]}
        for i, (uid, v) in enumerate(ranked)
    ]


def build_dashboard(db, user) -> dict:
    today = date.today()
    days = activity_days(db, user.id)
    subs = db.query(CodingSubmission).filter(CodingSubmission.user_id == user.id).all()
    solved_ids = {s.problem_id for s in subs if s.total and s.passed == s.total}
    zero_hint_solves = {s.problem_id for s in subs if s.total and s.passed == s.total and s.hints_used == 0}
    completed = db.query(InterviewSession).filter_by(user_id=user.id, completed=True).order_by(InterviewSession.created_at).all()
    used_today = db.query(HintUse).filter(HintUse.user_id == user.id, HintUse.day == today).count()
    longest = longest_streak(days)

    badges = [
        {"name": "First Solve", "description": "Pass every test on one problem", "earned": len(solved_ids) >= 1},
        {"name": "Interview Ready", "description": "Finish one mock interview", "earned": len(completed) >= 1},
        {"name": "3-Day Streak", "description": "Practise three days in a row", "earned": longest >= 3},
        {"name": "Week Warrior", "description": "Keep a seven-day streak", "earned": longest >= 7},
        {"name": "Problem Solver", "description": "Solve five different problems", "earned": len(solved_ids) >= 5},
        {"name": "Hint-Free Hero", "description": "Solve three problems without hints", "earned": len(zero_hint_solves) >= 3},
    ]
    activity = [
        {"day": (today - timedelta(days=i)).isoformat(), "active": (today - timedelta(days=i)) in days}
        for i in range(13, -1, -1)
    ]
    return {
        "user": {"id": user.id, "name": user.name},
        "streak": current_streak(days, today),
        "longest_streak": longest,
        "today_active": today in days,
        "problems_solved": len(solved_ids),
        "badges": badges,
        "hints": {
            "limit": DAILY_HINT_LIMIT,
            "used_today": used_today,
            "remaining_today": max(0, DAILY_HINT_LIMIT - used_today),
        },
        "activity": activity,
        "skill_gap": skill_gap(db, user.id),
        "readiness": readiness_summary(db, user),
        "progress": [
            {"date": s.created_at.date().isoformat(), "role": s.role, "score": s.overall_score}
            for s in completed if s.created_at
        ],
    }
