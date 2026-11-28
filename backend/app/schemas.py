from datetime import datetime
from typing import Annotated, Optional

from pydantic import BaseModel, ConfigDict, StringConstraints

from .access import Access
from .models import Role

# Leading/trailing whitespace is stripped first, so "   " fails min_length.
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
MAX_CONTENT_CHARS = 2_000_000


class DocCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title = "Untitled document"
    content_html: Annotated[str, StringConstraints(max_length=MAX_CONTENT_CHARS)] = ""


class DocUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Optional[Title] = None
    content_html: Optional[Annotated[str, StringConstraints(max_length=MAX_CONTENT_CHARS)]] = None


class DocSummary(BaseModel):
    id: int
    title: str
    owner_id: int
    owner_name: str
    role: Access
    created_at: datetime
    updated_at: datetime


class DocOut(DocSummary):
    content_html: str


class DocList(BaseModel):
    owned: list[DocSummary]
    shared: list[DocSummary]


class ShareCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    user_id: int
    role: Role


class ShareOut(BaseModel):
    user_id: int
    name: str
    email: str
    role: Role


MAX_COMMENT_CHARS = 2000


class CommentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_COMMENT_CHARS)]


class CommentOut(BaseModel):
    id: int
    doc_id: int
    author_id: int
    author_name: str
    body: str
    created_at: datetime
