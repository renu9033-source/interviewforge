from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app import config
from app.database import Base, SessionLocal, engine
from app.routers import coding, dashboard, interview, users
from app.seed import seed_problems


@asynccontextmanager
async def lifespan(_app: FastAPI):
    import app.models  # noqa: F401  registers tables on Base

    Base.metadata.create_all(bind=engine)
    # Small migration so databases created by earlier versions keep working
    if engine.dialect.name == "postgresql":
        with engine.begin() as conn:
            conn.execute(text(
                "ALTER TABLE interview_sessions ADD COLUMN IF NOT EXISTS persona VARCHAR(40) DEFAULT 'coach' NOT NULL"
            ))
    db = SessionLocal()
    try:
        seed_problems(db)
    finally:
        db.close()
    yield


app = FastAPI(title="InterviewForge API", version="3.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

for module in (users, interview, coding, dashboard):
    app.include_router(module.router, prefix="/api")


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "llm_provider": config.LLM_PROVIDER,
        "code_execution": config.CODE_EXECUTION_ENABLED,
        "modules": ["mock_interview", "resume_match", "coding_round", "readiness", "leaderboard", "csv_export"],
    }
