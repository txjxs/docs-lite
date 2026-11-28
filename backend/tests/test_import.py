import io
import zipfile

import pytest

from app.importers import MAX_IMPORT_BYTES

from .conftest import as_user


def make_docx(body_xml: str) -> bytes:
    """Minimal valid .docx (no python-docx dependency)."""
    w = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    files = {
        "[Content_Types].xml": (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>"
        ),
        "_rels/.rels": (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            "</Relationships>"
        ),
        "word/document.xml": f'<?xml version="1.0" encoding="UTF-8"?><w:document {w}><w:body>{body_xml}</w:body></w:document>',
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, content in files.items():
            z.writestr(name, content)
    return buf.getvalue()


def run(text: str, *props: str) -> str:
    rpr = "<w:rPr>" + "".join(f"<w:{p}/>" if p != "u" else '<w:u w:val="single"/>' for p in props) + "</w:rPr>"
    return f'<w:r>{rpr if props else ""}<w:t xml:space="preserve">{text}</w:t></w:r>'


def upload(client, user, filename, data, content_type="application/octet-stream"):
    return client.post("/api/import", files={"file": (filename, data, content_type)}, headers=as_user(user))


# ---------- happy paths ----------

def test_import_txt(client, users):
    r = upload(client, users["alice"], "notes.txt", b"Hello <b>world</b> & co\nline two\n\n\nSecond para\n")
    assert r.status_code == 201
    d = r.json()
    assert d["title"] == "notes" and d["role"] == "owner" and d["owner_id"] == users["alice"].id
    assert d["content_html"] == "<p>Hello &lt;b&gt;world&lt;/b&gt; &amp; co<br>line two</p><p>Second para</p>"


def test_import_txt_non_utf8_falls_back(client, users):
    r = upload(client, users["alice"], "legacy.txt", "café".encode("cp1252"))
    assert r.status_code == 201
    assert r.json()["content_html"] == "<p>café</p>"


def test_import_md(client, users):
    md = b"# Title\n\nSome **bold** and *it*.\n\n- a\n- b\n\n1. one\n2. two\n\n> quote\n\n```\ncode\n```\n"
    r = upload(client, users["alice"], "readme.MD", md)
    assert r.status_code == 201
    h = r.json()["content_html"]
    for frag in ("<h1>Title</h1>", "<strong>bold</strong>", "<em>it</em>", "<ul>", "<li>a</li>",
                 "<ol>", "<blockquote>", "<pre><code>code"):
        assert frag in h, frag


def test_import_md_strips_script_and_links(client, users):
    md = b"Hi <script>alert(1)</script> [x](javascript:alert(1)) <img src=x onerror=alert(1)>"
    h = upload(client, users["alice"], "x.md", md).json()["content_html"]
    assert "script" not in h and "javascript" not in h and "onerror" not in h and "<img" not in h
    assert "Hi" in h and "x" in h


def test_import_docx(client, users):
    body = (
        '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>' + run("Big title") + "</w:p>"
        "<w:p>" + run("bold", "b") + run(" ") + run("ital", "i") + run(" ") + run("under", "u") + "</w:p>"
    )
    r = upload(client, users["alice"], "Report Q3.docx", make_docx(body))
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["title"] == "Report Q3"
    assert "<h1>Big title</h1>" in d["content_html"]
    assert "<strong>bold</strong>" in d["content_html"]
    assert "<em>ital</em>" in d["content_html"]
    assert "<u>under</u>" in d["content_html"]


def test_imported_doc_is_listed_and_private(client, users):
    doc_id = upload(client, users["alice"], "a.txt", b"x").json()["id"]
    assert [d["id"] for d in client.get("/api/docs", headers=as_user(users["alice"])).json()["owned"]] == [doc_id]
    assert client.get(f"/api/docs/{doc_id}", headers=as_user(users["bob"])).status_code == 404


def test_exactly_2mb_ok(client, users):
    r = upload(client, users["alice"], "big.txt", b"a" * MAX_IMPORT_BYTES)
    assert r.status_code == 201


# ---------- rejects ----------

@pytest.mark.parametrize("name", ["evil.html", "pic.png", "doc.pdf", "noext", "old.doc", "x.txt.exe"])
def test_rejects_unsupported_type(client, users, name):
    r = upload(client, users["alice"], name, b"hello")
    assert r.status_code == 415
    err = r.json()["error"]
    assert err["code"] == "unsupported_type" and ".txt" in err["message"]


def test_rejects_oversize(client, users):
    r = upload(client, users["alice"], "big.txt", b"a" * (MAX_IMPORT_BYTES + 1))
    assert r.status_code == 413
    assert r.json()["error"]["code"] == "file_too_large"


@pytest.mark.parametrize("name,data", [
    ("empty.txt", b""),
    ("blank.txt", b"   \n\n  \t"),
    ("empty.md", b""),
    ("empty.docx", b""),
])
def test_rejects_empty(client, users, name, data):
    r = upload(client, users["alice"], name, data)
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "empty_file"


def test_rejects_docx_with_no_text(client, users):
    r = upload(client, users["alice"], "blank.docx", make_docx("<w:p></w:p>"))
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "empty_file"


def test_rejects_fake_docx(client, users):
    r = upload(client, users["alice"], "fake.docx", b"this is not a zip")
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "invalid_file"


def test_import_requires_auth(client):
    r = client.post("/api/import", files={"file": ("a.txt", b"x", "text/plain")})
    assert r.status_code == 401


def test_import_requires_file(client, users):
    r = client.post("/api/import", headers=as_user(users["alice"]))
    assert r.status_code == 422
    assert r.json()["error"]["details"][0]["field"] == "file"


def test_long_filename_title_truncated(client, users):
    r = upload(client, users["alice"], "x" * 300 + ".txt", b"hi")
    assert r.status_code == 201 and len(r.json()["title"]) == 200
