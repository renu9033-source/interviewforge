from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db, upsert_user

router = APIRouter(prefix="/users", tags=["users"])


class LoginIn(BaseModel):
    name: str
    email: str


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = upsert_user(db, body.name, body.email)
    return {"id": user.id, "name": user.name, "email": user.email}
