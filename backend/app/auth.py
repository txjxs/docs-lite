"""Mock auth: the frontend's user switcher sends X-User-Id. Missing/unknown -> 401."""
from typing import Optional

from fastapi import Depends, Header
from sqlmodel import Session

from .db import get_session
from .errors import AppError
from .models import User


def get_current_user(
    x_user_id: Optional[str] = Header(default=None),
    session: Session = Depends(get_session),
) -> User:
    if not x_user_id:
        raise AppError(401, "unauthorized", "Missing X-User-Id header")
    try:
        user_id = int(x_user_id)
    except ValueError:
        raise AppError(401, "unauthorized", "Invalid X-User-Id header")
    user = session.get(User, user_id)
    if user is None:
        raise AppError(401, "unauthorized", "Unknown user")
    return user
