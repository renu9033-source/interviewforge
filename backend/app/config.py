import os

from dotenv import load_dotenv

load_dotenv()


def _normalise_db_url(raw: str) -> str:
    # Render and Neon hand out postgres:// URLs; SQLAlchemy needs the driver name.
    if raw.startswith("postgres://"):
        return "postgresql+psycopg2://" + raw[len("postgres://"):]
    if raw.startswith("postgresql://"):
        return "postgresql+psycopg2://" + raw[len("postgresql://"):]
    return raw


DATABASE_URL = _normalise_db_url(
    os.getenv("DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/interviewforge")
)
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mock").lower()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")
CODE_EXECUTION_ENABLED = os.getenv("CODE_EXECUTION_ENABLED", "true").lower() == "true"
DAILY_HINT_LIMIT = int(os.getenv("DAILY_HINT_LIMIT", "5"))
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]

# Overall score weights (must sum to 1.0)
W_CONTENT, W_CLARITY, W_CONFIDENCE = 0.50, 0.25, 0.25
