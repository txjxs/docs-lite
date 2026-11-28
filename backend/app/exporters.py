"""Document -> downloadable formats. PDF is done client-side via the browser's print-to-PDF."""
import re
from urllib.parse import quote

from markdownify import markdownify


def to_markdown(title: str, content_html: str) -> str:
    # Underline has no Markdown equivalent; it is exported as plain text.
    body = markdownify(content_html or "", heading_style="ATX", bullets="-").strip()
    return f"# {title}\n\n{body}\n" if body else f"# {title}\n"


def content_disposition(title: str, ext: str) -> str:
    """attachment header with an ASCII fallback plus the exact UTF-8 name (RFC 6266 / 5987)."""
    base = re.sub(r"[\x00-\x1f\\/:*?\"<>|]+", "_", title).strip(" .") or "document"
    ascii_name = base.encode("ascii", "ignore").decode().strip() or "document"
    return f"attachment; filename=\"{ascii_name}.{ext}\"; filename*=UTF-8''{quote(base + '.' + ext)}"
