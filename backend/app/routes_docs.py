from fastapi import APIRouter, Depends, Response
from sqlalchemy import delete as sa_delete
from sqlmodel import Session, col, select

from .access import Access, Action, require_doc
from .auth import get_current_user
from .db import get_session
from .errors import AppError
from .exporters import content_disposition, to_markdown
from .models import Comment, Document, Share, User, utcnow
from .sanitize import sanitize_html
from .schemas import (
    DocCreate, DocList, DocOut, DocSummary, DocUpdate, ShareCreate, ShareOut,
)

router = APIRouter(prefix="/api/docs")


def _summary(doc: Document, owner: User, role: Access) -> DocSummary:
    return DocSummary(
        id=doc.id, title=doc.title, owner_id=doc.owner_id, owner_name=owner.name,
        role=role, created_at=doc.created_at, updated_at=doc.updated_at,
    )


def _out(session: Session, doc: Document, role: Access) -> DocOut:
    owner = session.get(User, doc.owner_id)
    return DocOut(**_summary(doc, owner, role).model_dump(), content_html=doc.content_html)


def create_document(session: Session, owner: User, title: str, content_html: str) -> Document:
    """Shared by POST /api/docs and POST /api/import."""
    doc = Document(owner_id=owner.id, title=title, content_html=sanitize_html(content_html))
    session.add(doc)
    session.commit()
    session.refresh(doc)
    return doc


# ---------- documents ----------

@router.get("", response_model=DocList)
def list_docs(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    owned = session.exec(
        select(Document).where(Document.owner_id == user.id).order_by(col(Document.updated_at).desc())
    ).all()
    shared_rows = session.exec(
        select(Document, Share, User)
        .join(Share, Share.doc_id == Document.id)
        .join(User, User.id == Document.owner_id)
        .where(Share.user_id == user.id)
        .order_by(col(Document.updated_at).desc())
    ).all()
    return DocList(
        owned=[_summary(d, user, Access.owner) for d in owned],
        shared=[_summary(d, owner, Access(s.role.value)) for d, s, owner in shared_rows],
    )


@router.post("", response_model=DocOut, status_code=201)
def create_doc(
    body: DocCreate = DocCreate(),
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    doc = create_document(session, user, body.title, body.content_html)
    return _out(session, doc, Access.owner)


@router.get("/{doc_id}", response_model=DocOut)
def get_doc(doc_id: int, user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    doc, access = require_doc(session, doc_id, user, Action.read)
    return _out(session, doc, access)


@router.patch("/{doc_id}", response_model=DocOut)
def update_doc(
    doc_id: int,
    body: DocUpdate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    doc, access = require_doc(session, doc_id, user, Action.edit)
    if body.title is not None:
        doc.title = body.title
    if body.content_html is not None:
        doc.content_html = sanitize_html(body.content_html)
    doc.updated_at = utcnow()
    session.add(doc)
    session.commit()
    session.refresh(doc)
    return _out(session, doc, access)


@router.delete("/{doc_id}", status_code=204)
def delete_doc(doc_id: int, user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    doc, _ = require_doc(session, doc_id, user, Action.manage)
    # Shares and comments must be gone before the doc row (FK). Without ORM relationships the unit of work
    # doesn't know the order, so delete them explicitly and flush first.
    session.exec(sa_delete(Share).where(Share.doc_id == doc.id))
    session.exec(sa_delete(Comment).where(Comment.doc_id == doc.id))
    session.flush()
    session.delete(doc)
    session.commit()
    return Response(status_code=204)


@router.get("/{doc_id}/export.md", response_class=Response)
def export_markdown(doc_id: int, user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    """Download as Markdown. Same rule as reading: owner, editor and viewer may export."""
    doc, _ = require_doc(session, doc_id, user, Action.read)
    return Response(
        content=to_markdown(doc.title, doc.content_html),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": content_disposition(doc.title, "md")},
    )


# ---------- sharing (owner only) ----------

def _shares(session: Session, doc_id: int) -> list[ShareOut]:
    rows = session.exec(
        select(Share, User).join(User, User.id == Share.user_id)
        .where(Share.doc_id == doc_id).order_by(User.name)
    ).all()
    return [ShareOut(user_id=u.id, name=u.name, email=u.email, role=s.role) for s, u in rows]


@router.get("/{doc_id}/shares", response_model=list[ShareOut])
def list_shares(doc_id: int, user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    require_doc(session, doc_id, user, Action.manage)
    return _shares(session, doc_id)


@router.post("/{doc_id}/shares", response_model=list[ShareOut])
def add_share(
    doc_id: int,
    body: ShareCreate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Grant or change a user's role (upsert). Returns the full share list."""
    doc, _ = require_doc(session, doc_id, user, Action.manage)
    if body.user_id == doc.owner_id:
        raise AppError(400, "invalid_share", "The owner already has full access")
    if session.get(User, body.user_id) is None:
        raise AppError(400, "invalid_share", "Unknown user")
    share = session.exec(
        select(Share).where(Share.doc_id == doc.id, Share.user_id == body.user_id)
    ).first()
    if share:
        share.role = body.role
    else:
        share = Share(doc_id=doc.id, user_id=body.user_id, role=body.role)
    session.add(share)
    session.commit()
    return _shares(session, doc.id)


@router.delete("/{doc_id}/shares/{user_id}", status_code=204)
def revoke_share(
    doc_id: int,
    user_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    doc, _ = require_doc(session, doc_id, user, Action.manage)
    share = session.exec(select(Share).where(Share.doc_id == doc.id, Share.user_id == user_id)).first()
    if share is None:
        raise AppError(404, "not_found", "Share not found")
    session.delete(share)
    session.commit()
    return Response(status_code=204)
