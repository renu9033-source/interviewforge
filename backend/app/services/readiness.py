"""Readiness score and trend forecast.

readiness = 0.7 * average interview score + 0.3 * average coding score (0-100 scales).
The trend uses an ordinary least-squares line through interview scores (numpy.polyfit),
which gives a slope per session and a simple forecast for the next session.
"""
import numpy as np

from app.models import CodingSubmission, InterviewSession


def readiness_summary(db, user) -> dict:
    sessions = (
        db.query(InterviewSession)
        .filter_by(user_id=user.id, completed=True)
        .order_by(InterviewSession.created_at)
        .all()
    )
    interview_scores = [s.overall_score for s in sessions if s.overall_score is not None]

    best: dict[int, float] = {}
    for sub in db.query(CodingSubmission).filter_by(user_id=user.id).all():
        best[sub.problem_id] = max(best.get(sub.problem_id, 0.0), sub.score)

    interview_avg = float(np.mean(interview_scores)) if interview_scores else None
    coding_avg = float(np.mean(list(best.values()))) if best else None

    if interview_avg is not None and coding_avg is not None:
        value = 0.7 * interview_avg + 0.3 * coding_avg
    elif interview_avg is not None:
        value = interview_avg
    elif coding_avg is not None:
        value = coding_avg
    else:
        value = 0.0

    slope, predicted = 0.0, None
    if len(interview_scores) >= 2:
        x = np.arange(len(interview_scores))
        slope, intercept = np.polyfit(x, interview_scores, 1)
        predicted = float(np.clip(slope * len(interview_scores) + intercept, 0, 100))
        slope = float(slope)

    return {
        "readiness": round(float(value), 1),
        "interview_avg": round(interview_avg, 1) if interview_avg is not None else None,
        "coding_avg": round(coding_avg, 1) if coding_avg is not None else None,
        "trend_per_session": round(slope, 2),
        "predicted_next": round(predicted, 1) if predicted is not None else None,
        "points": [round(s, 1) for s in interview_scores],
    }
