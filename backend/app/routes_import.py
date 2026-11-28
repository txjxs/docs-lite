from fastapi import APIRouter, Depends, File, Request, UploadFile
from sqlmodel import Session

from .access import Access
from .auth import get_current_user
from .db import get_session
from .errors import AppError
from .importers import (
    MAX_IMPORT_BYTES, SUPPORTED_EXTENSIONS, EmptyImport, ImportError_, convert, extension, title_from_filename,
)
from .models import User
from .routes_docs import _out, create_document
from .sanitize import sanitize_html
from .schemas import DocOut

router = APIRouter(prefix="/api")

_SUPPORTED = ", ".join(SUPPORTED_EXTENSIONS)
_MULTIPART_OVERHEAD = 64 * 1024


@router.post("/import", response_model=DocOut, status_code=201)
async def import_file(
    request: Request,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Upload .txt / .md / .docx (max 2 MB) -> new document owned by the caller."""
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > MAX_IMPORT_BYTES + _MULTIPART_OVERHEAD:
        raise AppError(413, "file_too_large", "File is larger than the 2 MB limit")

    if extension(file.filename or "") not in SUPPORTED_EXTENSIONS:
        raise AppError(415, "unsupported_type", f"Unsupported file type. Supported: {_SUPPORTED}")

    data = await file.read(MAX_IMPORT_BYTES + 1)
    if len(data) > MAX_IMPORT_BYTES:
        raise AppError(413, "file_too_large", "File is larger than the 2 MB limit")
    if not data:
        raise AppError(400, "empty_file", "The file is empty")

    try:
        raw_html = convert(file.filename, data)
    except EmptyImport as exc:
        raise AppError(400, "empty_file", str(exc))
    except ImportError_ as exc:
        raise AppError(400, "invalid_file", str(exc))

    clean = sanitize_html(raw_html)
    if not clean.strip():
        raise AppError(400, "empty_file", "The file has no importable text")

    doc = create_document(session, user, title_from_filename(file.filename), clean)
    return _out(session, doc, Access.owner)
