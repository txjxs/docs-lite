from sqlmodel import Session, select

from .models import User

SEED_USERS = [
    ("Alice", "alice@example.com"),
    ("Bob", "bob@example.com"),
    ("Carol", "carol@example.com"),
]


def seed_users(session: Session) -> None:
    """Idempotent: inserts any seed user whose email is missing."""
    existing = set(session.exec(select(User.email)).all())
    for name, email in SEED_USERS:
        if email not in existing:
            session.add(User(name=name, email=email))
    session.commit()
