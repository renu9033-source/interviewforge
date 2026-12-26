import pandas as pd
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db, user_by_email
from app.models import InterviewAnswer, InterviewSession
from app.services.analytics import build_dashboard, weekly_leaderboard

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard/{email}")
def dashboard(email: str, db: Session = Depends(get_db)):
    user = user_by_email(db, email)
    return build_dashboard(db, user)


@router.get("/leaderboard")
def leaderboard(db: Session = Depends(get_db)):
    return {"window": "last 7 days", "rows": weekly_leaderboard(db)}


@router.get("/export/{email}/csv")
def export_csv(email: str, db: Session = Depends(get_db)):
    """Every scored answer as a tidy table, ready for pandas, Excel, or a notebook."""
    user = user_by_email(db, email)
    rows = (
        db.query(InterviewAnswer, InterviewSession)
        .join(InterviewSession, InterviewAnswer.session_id == InterviewSession.id)
        .filter(InterviewSession.user_id == user.id)
        .order_by(InterviewSession.id, InterviewAnswer.question_index)
        .all()
    )
    records = [
        {
            "session_id": s.id,
            "role": s.role,
            "persona": s.persona,
            "session_date": s.created_at.date().isoformat() if s.created_at else None,
            "question_index": a.question_index,
            "question": a.question,
            "content": a.content,
            "clarity": a.clarity,
            "confidence": a.confidence,
            "wpm": a.wpm,
            "filler_count": a.filler_count,
            "duration_sec": a.duration_sec,
            "scored_by": a.scored_by,
        }
        for a, s in rows
    ]
    df = pd.DataFrame(records)
    body = df.to_csv(index=False) if not df.empty else "session_id,role\n"
    return Response(
        content=body,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="interviewforge_{user.id}.csv"'},
    )
