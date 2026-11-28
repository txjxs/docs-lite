"""Document-level comments. Anyone with access can read and add; author or doc owner can delete."""
from fastapi import APIRouter, Depends, Response
from sqlmodel import Session, select

from .access import Access, Action, require_doc
from .auth import get_current_user
from .db import get_session
from .errors import AppError
from .models import Comment, User
from .schemas import CommentCreate, CommentOut

router = APIRouter(prefix="/api/docs/{doc_id}/comments")


def _out(c: Comment, author: User) -> CommentOut:
    return CommentOut(id=c.id, doc_id=c.doc_id, author_id=c.author_id, author_name=author.name,
                      body=c.body, created_at=c.created_at)


@router.get("", response_model=list[CommentOut])
def list_comments(doc_id: int, user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    require_doc(session, doc_id, user, Action.comment)
    rows = session.exec(
        select(Comment, User).join(User, User.id == Comment.author_id)
        .where(Comment.doc_id == doc_id).order_by(Comment.created_at, Comment.id)
    ).all()
    return [_out(c, a) for c, a in rows]


@router.post("", response_model=CommentOut, status_code=201)
def add_comment(
    doc_id: int,
    body: CommentCreate,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    require_doc(session, doc_id, user, Action.comment)
    comment = Comment(doc_id=doc_id, author_id=user.id, body=body.body)
    session.add(comment)
    session.commit()
    session.refresh(comment)
    return _out(comment, user)


@router.delete("/{comment_id}", status_code=204)
def delete_comment(
    doc_id: int,
    comment_id: int,
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    _, access = require_doc(session, doc_id, user, Action.comment)
    comment = session.get(Comment, comment_id)
    if comment is None or comment.doc_id != doc_id:
        raise AppError(404, "not_found", "Comment not found")
    if comment.author_id != user.id and access is not Access.owner:
        raise AppError(403, "forbidden", "Only the comment's author or the document owner can delete it")
    session.delete(comment)
    session.commit()
    return Response(status_code=204)
