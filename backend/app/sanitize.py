"""Single choke point for stored HTML. Everything written to Document.content_html goes through here."""
import nh3

ALLOWED_TAGS = {
    "p", "h1", "h2", "h3", "strong", "em", "u", "ul", "ol", "li",
    "br", "blockquote", "code", "pre",
}


def sanitize_html(html: str) -> str:
    # No attributes at all (kills on*-handlers, style, href=javascript:, etc.).
    # <script>/<style> are dropped *with* their content; other disallowed tags are unwrapped.
    return nh3.clean(html or "", tags=ALLOWED_TAGS, attributes={}, strip_comments=True)
