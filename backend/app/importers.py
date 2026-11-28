"""File -> HTML converters for POST /api/import. Output is sanitized by the caller."""
import html
import io
import re
import zipfile

import mammoth
import markdown

MAX_IMPORT_BYTES = 2 * 1024 * 1024
SUPPORTED_EXTENSIONS = (".txt", ".md", ".docx")


class ImportError_(ValueError):
    """Content-level problem (corrupt docx, etc.)."""


class EmptyImport(ImportError_):
    """File has no importable text."""


def decode_text(data: bytes) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def txt_to_html(text: str) -> str:
    # Blank line(s) -> new paragraph; single newline -> <br>. Everything escaped.
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    paragraphs = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    return "".join(
        "<p>" + "<br>".join(html.escape(line) for line in p.strip("\n").split("\n")) + "</p>"
        for p in paragraphs
    )


def md_to_html(text: str) -> str:
    return markdown.markdown(text, extensions=["fenced_code", "sane_lists"])


# Keep underline (mammoth drops it by default); everything else uses mammoth's defaults.
_DOCX_STYLE_MAP = "u => u"


def docx_to_html(data: bytes) -> str:
    if not zipfile.is_zipfile(io.BytesIO(data)):
        raise ImportError_("This .docx file is corrupt or not a Word document")
    try:
        result = mammoth.convert_to_html(io.BytesIO(data), style_map=_DOCX_STYLE_MAP)
    except Exception as exc:  # mammoth raises a variety of errors on malformed input
        raise ImportError_("Could not read this .docx file") from exc
    return result.value


def convert(filename: str, data: bytes) -> str:
    ext = extension(filename)
    if ext == ".docx":
        return docx_to_html(data)
    text = decode_text(data)
    if not text.strip():
        raise EmptyImport("The file is empty")
    return md_to_html(text) if ext == ".md" else txt_to_html(text)


def extension(filename: str) -> str:
    m = re.search(r"\.[A-Za-z0-9]+$", filename or "")
    return m.group(0).lower() if m else ""


def title_from_filename(filename: str) -> str:
    stem = re.sub(r"\.[A-Za-z0-9]+$", "", (filename or "").rsplit("/", 1)[-1].rsplit("\\", 1)[-1])
    stem = stem.strip()[:200].strip()
    return stem or "Imported document"
