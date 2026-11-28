import pytest

from .conftest import as_user

HTML = ("<h2>Plan</h2><p><strong>bold</strong> <em>it</em> <u>under</u></p>"
        "<ul><li><p>a</p></li><li><p>b</p></li></ul><ol><li><p>one</p></li></ol>")


@pytest.fixture
def doc(client, users):
    h = as_user(users["alice"])
    doc_id = client.post("/api/docs", json={"title": "Q3 Plan", "content_html": HTML}, headers=h).json()["id"]
    client.post(f"/api/docs/{doc_id}/shares", json={"user_id": users["bob"].id, "role": "viewer"}, headers=h)
    return doc_id


def test_export_markdown_content(client, users, doc):
    r = client.get(f"/api/docs/{doc}/export.md", headers=as_user(users["alice"]))
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/markdown")
    assert r.text == "# Q3 Plan\n\n## Plan\n\n**bold** *it* under\n\n- a\n- b\n\n1. one\n"


def test_export_filename_header(client, users, doc):
    r = client.get(f"/api/docs/{doc}/export.md", headers=as_user(users["alice"]))
    cd = r.headers["content-disposition"]
    assert cd.startswith("attachment;") and 'filename="Q3 Plan.md"' in cd and "filename*=UTF-8''Q3%20Plan.md" in cd


def test_export_unsafe_and_unicode_title(client, users):
    h = as_user(users["alice"])
    doc_id = client.post("/api/docs", json={"title": 'Café / "notes"'}, headers=h).json()["id"]
    cd = client.get(f"/api/docs/{doc_id}/export.md", headers=h).headers["content-disposition"]
    assert "/" not in cd.split("filename=")[1].split(";")[0]          # no path separators
    assert "filename*=UTF-8''Caf%C3%A9%20_%20_notes_.md" in cd


def test_export_empty_doc(client, users):
    h = as_user(users["alice"])
    doc_id = client.post("/api/docs", json={"title": "Empty"}, headers=h).json()["id"]
    assert client.get(f"/api/docs/{doc_id}/export.md", headers=h).text == "# Empty\n"


@pytest.mark.parametrize("who,status", [("alice", 200), ("bob", 200), ("carol", 404)])
def test_export_permissions(client, users, doc, who, status):
    # owner and viewer can export (same as read); a user with no access gets 404
    assert client.get(f"/api/docs/{doc}/export.md", headers=as_user(users[who])).status_code == status


def test_export_requires_auth(client, doc):
    assert client.get(f"/api/docs/{doc}/export.md").status_code == 401
