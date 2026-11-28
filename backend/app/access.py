"""Single source of truth for document permissions (see ARCHITECTURE.md).

| Action                  | Owner | Editor | Viewer | None |
|-------------------------|-------|--------|--------|------|
| Read                    |  ok   |  ok    |  ok    | 404  |
| Edit title/content      |  ok   |  ok    |  403   | 404  |
| Delete / share / revoke |  ok   |  403   |  403   | 404  |
| Read / add comments     |  ok   |  ok    |  ok    | 404  |
| Delete a comment        |  any  |  own   |  own   | 404  |
"""
from enum import Enum
from typing import Optional

from sqlmodel import Session, select

from .errors import AppError
from .models import Document, Share, User


class Access(str, Enum):
    owner = "owner"
    editor = "editor"
    viewer = "viewer"


class Action(str, Enum):
    read = "read"
    edit = "edit"
    manage = "manage"  # delete, share, revoke
    comment = "comment"  # read + add comments


ALLOWED: dict[Action, set[Access]] = {
    Action.read: {Access.owner, Access.editor, Access.viewer},
    Action.edit: {Access.owner, Access.editor},
    Action.manage: {Access.owner},
    Action.comment: {Access.owner, Access.editor, Access.viewer},
}


def get_access(session: Session, doc: Document, user: User) -> Optional[Access]:
    if doc.owner_id == user.id:
        return Access.owner
    share = session.exec(
        select(Share).where(Share.doc_id == doc.id, Share.user_id == user.id)
    ).first()
    return Access(share.role.value) if share else None


def require_doc(session: Session, doc_id: int, user: User, action: Action) -> tuple[Document, Access]:
    """Load a doc and enforce `action`. No access -> 404 (don't leak existence); insufficient -> 403."""
    doc = session.get(Document, doc_id)
    access = get_access(session, doc, user) if doc else None
    if doc is None or access is None:
        raise AppError(404, "not_found", "Document not found")
    if access not in ALLOWED[action]:
        raise AppError(403, "forbidden", f"Your role ({access.value}) cannot {action.value} this document")
    return doc, access
