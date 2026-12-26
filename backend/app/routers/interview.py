from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db, upsert_user
from app.models import InterviewAnswer, InterviewSession
from app.services import llm, scoring
from app.services.match import match_resume
from app.services.resume import extract_text_from_pdf

router = APIRouter(prefix="/interview", tags=["interview"])
MAX_RESUME_BYTES = 5 * 1024 * 1024


class AnswerIn(BaseModel):
    question_index: int
    transcript: str
    duration_sec: float = 0.0


def _answer_dict(a: InterviewAnswer) -> dict:
    return {
        "question_index": a.question_index,
        "question": a.question,
        "transcript": a.transcript,
        "content": a.content,
        "clarity": a.clarity,
        "confidence": a.confidence,
        "feedback": a.feedback,
        "tip": a.tip,
        "wpm": a.wpm,
        "filler_count": a.filler_count,
        "scored_by": a.scored_by,
    }


def _read_pdf(upload: UploadFile) -> str:
    raw = upload.file.read()
    if len(raw) > MAX_RESUME_BYTES:
        raise HTTPException(413, "Resume must be under 5 MB")
    try:
        text = extract_text_from_pdf(raw)
    except Exception:  # noqa: BLE001
        raise HTTPException(400, "Could not read this PDF")
    if len(text) < 80:
        raise HTTPException(400, "Resume has too little readable text. Is it a scanned image?")
    return text


@router.post("/match")
def resume_match(job_description: str = Form(...), resume: UploadFile = File(...)):
    if len(job_description.strip()) < 40:
        raise HTTPException(400, "Paste a fuller job description (at least a few sentences)")
    text = _read_pdf(resume)
    return match_resume(text, job_description)


@router.post("/start")
def start_interview(
    name: str = Form(...),
    email: str = Form(...),
    role: str = Form(...),
    job_description: str = Form(...),
    num_questions: int = Form(5),
    persona: str = Form("coach"),
    resume: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    user = upsert_user(db, name, email)
    text = _read_pdf(resume)
    persona = llm.normalise_persona(persona)
    n = max(3, min(num_questions, 8))
    questions, source = llm.generate_questions(role, text, job_description, n, persona)
    session = InterviewSession(
        user_id=user.id, role=role, job_description=job_description,
        resume_text=text, questions=questions, persona=persona,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return {
        "session_id": session.id,
        "role": role,
        "persona": persona,
        "questions": questions,
        "question_source": source,
    }


@router.post("/{session_id}/answer")
def submit_answer(session_id: int, body: AnswerIn, db: Session = Depends(get_db)):
    session = db.get(InterviewSession, session_id)
    if session is None:
        raise HTTPException(404, "Interview session not found")
    if session.completed:
        raise HTTPException(400, "This interview is already finished")
    if not 0 <= body.question_index < len(session.questions):
        raise HTTPException(400, "Invalid question index")

    transcript = body.transcript.strip()
    if len(transcript.split()) < 8:
        raise HTTPException(400, "Answer is too short to score. Speak or type a few full sentences.")

    question = session.questions[body.question_index]
    metrics = scoring.speech_metrics(transcript, body.duration_sec)
    ev, source = llm.evaluate_answer(session.role, question, transcript, metrics, session.persona)
    confidence = (
        scoring.blend_confidence(ev["confidence"], metrics["audio_confidence"])
        if body.duration_sec > 0 else ev["confidence"]
    )

    db.query(InterviewAnswer).filter_by(session_id=session.id, question_index=body.question_index).delete()
    answer = InterviewAnswer(
        session_id=session.id, question_index=body.question_index, question=question,
        transcript=transcript, duration_sec=body.duration_sec, wpm=metrics["wpm"],
        filler_count=metrics["filler_count"], content=ev["content"], clarity=ev["clarity"],
        confidence=confidence, feedback=ev["feedback"], tip=ev["tip"], scored_by=source,
    )
    db.add(answer)
    db.commit()
    return {**_answer_dict(answer), "metrics": metrics}


@router.post("/{session_id}/finish")
def finish_interview(session_id: int, db: Session = Depends(get_db)):
    session = db.get(InterviewSession, session_id)
    if session is None:
        raise HTTPException(404, "Interview session not found")
    answers = db.query(InterviewAnswer).filter_by(session_id=session.id).all()
    if not answers:
        raise HTTPException(400, "Answer at least one question first")

    content = sum(a.content for a in answers) / len(answers)
    clarity = sum(a.clarity for a in answers) / len(answers)
    confidence = sum(a.confidence for a in answers) / len(answers)
    session.overall_score = scoring.overall_score(content, clarity, confidence)
    session.completed = True
    db.commit()
    return {
        "session_id": session.id,
        "role": session.role,
        "persona": session.persona,
        "overall": session.overall_score,
        "content": round(content, 1),
        "clarity": round(clarity, 1),
        "confidence": round(confidence, 1),
        "answers": [_answer_dict(a) for a in answers],
    }
