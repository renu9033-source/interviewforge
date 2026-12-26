from datetime import date

from sqlalchemy import JSON, Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import relationship

from app.database import Base


def today_utc() -> date:
    return date.today()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class InterviewSession(Base):
    __tablename__ = "interview_sessions"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    role = Column(String(200), nullable=False)
    job_description = Column(Text, nullable=False)
    resume_text = Column(Text, nullable=False)
    questions = Column(JSON, nullable=False)
    persona = Column(String(40), default="coach", nullable=False)
    completed = Column(Boolean, default=False, nullable=False)
    overall_score = Column(Float, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    answers = relationship(
        "InterviewAnswer",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="InterviewAnswer.question_index",
    )


class InterviewAnswer(Base):
    __tablename__ = "interview_answers"
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey("interview_sessions.id", ondelete="CASCADE"), index=True, nullable=False)
    question_index = Column(Integer, nullable=False)
    question = Column(Text, nullable=False)
    transcript = Column(Text, nullable=False)
    duration_sec = Column(Float, default=0.0)
    wpm = Column(Float, default=0.0)
    filler_count = Column(Integer, default=0)
    content = Column(Float, nullable=False)
    clarity = Column(Float, nullable=False)
    confidence = Column(Float, nullable=False)
    feedback = Column(Text, nullable=False)
    tip = Column(Text, nullable=False)
    scored_by = Column(String(40), default="unknown")
    day = Column(Date, default=today_utc, index=True)
    created_at = Column(DateTime, server_default=func.now())
    session = relationship("InterviewSession", back_populates="answers")


class CodingProblem(Base):
    __tablename__ = "coding_problems"
    id = Column(Integer, primary_key=True)
    slug = Column(String(80), unique=True, nullable=False)
    title = Column(String(200), nullable=False)
    difficulty = Column(String(20), nullable=False)
    topic = Column(String(80), index=True, nullable=False)
    statement = Column(Text, nullable=False)
    function_name = Column(String(80), nullable=False)
    starter_code = Column(Text, nullable=False)
    tests = Column(JSON, nullable=False)
    hints = Column(JSON, nullable=False)


class CodingSubmission(Base):
    __tablename__ = "coding_submissions"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    problem_id = Column(Integer, ForeignKey("coding_problems.id", ondelete="CASCADE"), index=True, nullable=False)
    code = Column(Text, nullable=False)
    passed = Column(Integer, default=0)
    total = Column(Integer, default=0)
    score = Column(Float, default=0.0)
    hints_used = Column(Integer, default=0)
    review = Column(JSON, nullable=True)
    day = Column(Date, default=today_utc, index=True)
    created_at = Column(DateTime, server_default=func.now())


class HintUse(Base):
    __tablename__ = "hint_uses"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    problem_id = Column(Integer, ForeignKey("coding_problems.id", ondelete="CASCADE"), index=True, nullable=False)
    day = Column(Date, default=today_utc, index=True)
    created_at = Column(DateTime, server_default=func.now())
