from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from .auth import get_current_user
from .db import get_session
from .models import User

router = APIRouter(prefix="/api")


@router.get("/users", response_model=list[User])
def list_users(session: Session = Depends(get_session)):
    # Public on purpose: the user switcher needs it before anyone is "signed in".
    return session.exec(select(User).order_by(User.id)).all()


@router.get("/me", response_model=User)
def me(user: User = Depends(get_current_user)):
    return user
