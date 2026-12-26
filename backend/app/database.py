from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.orm import Session

from app.config import DATABASE_URL

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def upsert_user(db: Session, name: str, email: str):
    from app.models import User

    name, email = name.strip(), email.strip().lower()
    if not name or "@" not in email:
        raise HTTPException(400, "Enter a name and a valid email")
    user = db.query(User).filter_by(email=email).first()
    if user is None:
        user = User(name=name, email=email)
        db.add(user)
    elif user.name != name:
        user.name = name
    db.commit()
    db.refresh(user)
    return user


def user_by_email(db: Session, email: str):
    from app.models import User

    user = db.query(User).filter_by(email=email.strip().lower()).first()
    if user is None:
        raise HTTPException(404, "Unknown user. Log in first.")
    return user
