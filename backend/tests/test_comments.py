"""Comments: Alice owns, Bob = editor, Carol = viewer, Dave = no access."""
import pytest
from sqlmodel import select

from app.models import Comment, User

from .conftest import as_user


@pytest.fixture
def people(session, users):
    dave = User(name="Dave", email="dave@example.com")
    session.add(dave)
    session.commit()
    session.refresh(dave)
    return {**users, "dave": dave}


@pytest.fixture
def doc(client, people):
    h = as_user(people["alice"])
    doc_id = client.post("/api/docs", json={"title": "Plan"}, headers=h).json()["id"]
    for who, role in (("bob", "editor"), ("carol", "viewer")):
        client.post(f"/api/docs/{doc_id}/shares", json={"user_id": people[who].id, "role": role}, headers=h)
    return doc_id


def add(client, user, doc_id, body="hi"):
    return client.post(f"/api/docs/{doc_id}/comments", json={"body": body}, headers=as_user(user))


# ---------- who can read / add ----------

@pytest.mark.parametrize("who,status", [("alice", 201), ("bob", 201), ("carol", 201), ("dave", 404)])
def test_add_comment_matrix(client, people, doc, who, status):
    r = add(client, people[who], doc, f"from {who}")
    assert r.status_code == status
    if status == 201:
        c = r.json()
        assert c["author_id"] == people[who].id and c["author_name"] == people[who].name and c["body"] == f"from {who}"


@pytest.mark.parametrize("who,status", [("alice", 200), ("bob", 200), ("carol", 200), ("dave", 404)])
def test_list_comments_matrix(client, people, doc, who, status):
    add(client, people["alice"], doc, "first")
    add(client, people["carol"], doc, "second")
    r = client.get(f"/api/docs/{doc}/comments", headers=as_user(people[who]))
    assert r.status_code == status
    if status == 200:
        assert [(c["author_name"], c["body"]) for c in r.json()] == [("Alice", "first"), ("Carol", "second")]


def test_comments_require_auth(client, doc):
    assert client.get(f"/api/docs/{doc}/comments").status_code == 401
    assert client.post(f"/api/docs/{doc}/comments", json={"body": "x"}).status_code == 401


def test_comment_on_missing_doc_is_404(client, people):
    assert add(client, people["alice"], 999).status_code == 404


# ---------- who can delete ----------

# (author, deleter) -> status
DELETE_CASES = [
    ("carol", "carol", 204),   # author deletes own
    ("bob", "bob", 204),
    ("carol", "alice", 204),   # owner moderates anyone's comment
    ("alice", "bob", 403),     # editor can't delete others'
    ("bob", "carol", 403),     # viewer can't delete others'
    ("alice", "dave", 404),    # no access at all
]


@pytest.mark.parametrize("author,deleter,status", DELETE_CASES)
def test_delete_comment_rules(client, people, doc, author, deleter, status):
    cid = add(client, people[author], doc).json()["id"]
    r = client.delete(f"/api/docs/{doc}/comments/{cid}", headers=as_user(people[deleter]))
    assert r.status_code == status
    remaining = [c["id"] for c in client.get(f"/api/docs/{doc}/comments", headers=as_user(people["alice"])).json()]
    assert (cid in remaining) == (status != 204)


def test_delete_comment_from_other_doc_is_404(client, people, doc):
    other = client.post("/api/docs", json={"title": "Other"}, headers=as_user(people["alice"])).json()["id"]
    cid = add(client, people["alice"], other).json()["id"]
    r = client.delete(f"/api/docs/{doc}/comments/{cid}", headers=as_user(people["alice"]))
    assert r.status_code == 404


def test_revoked_user_loses_comment_access_but_comment_stays(client, people, doc):
    add(client, people["carol"], doc, "keep me")
    client.delete(f"/api/docs/{doc}/shares/{people['carol'].id}", headers=as_user(people["alice"]))
    assert client.get(f"/api/docs/{doc}/comments", headers=as_user(people["carol"])).status_code == 404
    bodies = [c["body"] for c in client.get(f"/api/docs/{doc}/comments", headers=as_user(people["alice"])).json()]
    assert bodies == ["keep me"]


# ---------- validation ----------

@pytest.mark.parametrize("body", ["", "   \n ", "x" * 2001])
def test_comment_validation(client, people, doc, body):
    r = add(client, people["alice"], doc, body)
    assert r.status_code == 422
    assert r.json()["error"]["details"][0]["field"] == "body"


def test_comment_trimmed_and_html_kept_as_text(client, people, doc):
    # Comments are plain text: stored verbatim (trimmed) and rendered as text by React, never as HTML.
    r = add(client, people["alice"], doc, "  <script>alert(1)</script> & co  ")
    assert r.json()["body"] == "<script>alert(1)</script> & co"


def test_unknown_fields_rejected(client, people, doc):
    r = client.post(f"/api/docs/{doc}/comments", json={"body": "x", "author_id": 2}, headers=as_user(people["carol"]))
    assert r.status_code == 422


# ---------- cascade ----------

def test_deleting_doc_deletes_its_comments(client, people, doc, session):
    add(client, people["bob"], doc)
    add(client, people["carol"], doc)
    assert client.delete(f"/api/docs/{doc}", headers=as_user(people["alice"])).status_code == 204
    assert session.exec(select(Comment).where(Comment.doc_id == doc)).all() == []
