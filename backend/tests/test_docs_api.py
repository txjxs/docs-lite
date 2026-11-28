"""HTTP-level permission matrix + document/share behaviour.

Setup per test: Alice owns a doc, Bob = editor, Carol = viewer, Dave = stranger (no access).
"""
import pytest
from sqlmodel import select

from app.models import Share, User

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
    r = client.post("/api/docs", json={"title": "Plan", "content_html": "<p>hi</p>"},
                    headers=as_user(people["alice"]))
    assert r.status_code == 201
    doc_id = r.json()["id"]
    for who, role in (("bob", "editor"), ("carol", "viewer")):
        r = client.post(f"/api/docs/{doc_id}/shares", json={"user_id": people[who].id, "role": role},
                        headers=as_user(people["alice"]))
        assert r.status_code == 200
    return doc_id


# ---------- permission matrix: owner / editor / viewer / stranger x read / edit / delete / share ----------

ROLES = {"alice": "owner", "bob": "editor", "carol": "viewer", "dave": None}
EXPECTED = {
    #           read  edit  delete share
    "owner":  (200,  200,  204,   200),
    "editor": (200,  200,  403,   403),
    "viewer": (200,  403,  403,   403),
    None:     (404,  404,  404,   404),
}


@pytest.mark.parametrize("who", list(ROLES))
def test_read(client, people, doc, who):
    r = client.get(f"/api/docs/{doc}", headers=as_user(people[who]))
    assert r.status_code == EXPECTED[ROLES[who]][0]
    if r.status_code == 200:
        assert r.json()["role"] == ROLES[who]


@pytest.mark.parametrize("who", list(ROLES))
def test_edit(client, people, doc, who):
    r = client.patch(f"/api/docs/{doc}", json={"title": "New", "content_html": "<p>x</p>"},
                     headers=as_user(people[who]))
    assert r.status_code == EXPECTED[ROLES[who]][1]
    title = client.get(f"/api/docs/{doc}", headers=as_user(people["alice"])).json()["title"]
    assert title == ("New" if r.status_code == 200 else "Plan")


@pytest.mark.parametrize("who", list(ROLES))
def test_delete(client, people, doc, who):
    r = client.delete(f"/api/docs/{doc}", headers=as_user(people[who]))
    assert r.status_code == EXPECTED[ROLES[who]][2]
    still_there = client.get(f"/api/docs/{doc}", headers=as_user(people["alice"])).status_code == 200
    assert still_there == (r.status_code != 204)


@pytest.mark.parametrize("who", list(ROLES))
def test_share(client, people, doc, who):
    h = as_user(people[who])
    expected = EXPECTED[ROLES[who]][3]
    assert client.get(f"/api/docs/{doc}/shares", headers=h).status_code == expected
    r = client.post(f"/api/docs/{doc}/shares", json={"user_id": people["dave"].id, "role": "viewer"}, headers=h)
    assert r.status_code == expected
    r = client.delete(f"/api/docs/{doc}/shares/{people['carol'].id}", headers=h)
    assert r.status_code == (204 if expected == 200 else expected)


def test_no_access_is_indistinguishable_from_missing(client, people, doc):
    h = as_user(people["dave"])
    a = client.get(f"/api/docs/{doc}", headers=h)
    b = client.get("/api/docs/999999", headers=h)
    assert a.status_code == b.status_code == 404
    assert a.json() == b.json()


@pytest.mark.parametrize("method", ["get", "patch", "delete"])
def test_doc_routes_require_auth(client, doc, method):
    kwargs = {"json": {"title": "x"}} if method == "patch" else {}
    r = getattr(client, method)(f"/api/docs/{doc}", **kwargs)
    assert r.status_code == 401
    assert client.get("/api/docs").status_code == 401
    assert client.post("/api/docs", json={}).status_code == 401


# ---------- dashboard ----------

def test_list_owned_and_shared(client, people, doc):
    alice = client.get("/api/docs", headers=as_user(people["alice"])).json()
    assert [d["id"] for d in alice["owned"]] == [doc] and alice["shared"] == []
    assert alice["owned"][0]["role"] == "owner"

    bob = client.get("/api/docs", headers=as_user(people["bob"])).json()
    assert bob["owned"] == []
    assert [(d["id"], d["role"], d["owner_name"]) for d in bob["shared"]] == [(doc, "editor", "Alice")]

    carol = client.get("/api/docs", headers=as_user(people["carol"])).json()
    assert carol["shared"][0]["role"] == "viewer"

    dave = client.get("/api/docs", headers=as_user(people["dave"])).json()
    assert dave == {"owned": [], "shared": []}


def test_list_has_no_content(client, people, doc):
    item = client.get("/api/docs", headers=as_user(people["alice"])).json()["owned"][0]
    assert "content_html" not in item


# ---------- create / update / validation ----------

def test_create_defaults(client, people):
    r = client.post("/api/docs", headers=as_user(people["alice"]))
    assert r.status_code == 201
    body = r.json()
    assert body["title"] == "Untitled document" and body["content_html"] == "" and body["role"] == "owner"


@pytest.mark.parametrize("title", ["", "   ", "x" * 201])
def test_title_validation(client, people, doc, title):
    h = as_user(people["alice"])
    for r in (client.post("/api/docs", json={"title": title}, headers=h),
              client.patch(f"/api/docs/{doc}", json={"title": title}, headers=h)):
        assert r.status_code == 422
        err = r.json()["error"]
        assert err["code"] == "validation_error" and err["details"][0]["field"] == "title"


def test_title_trimmed_and_200_ok(client, people):
    h = as_user(people["alice"])
    assert client.post("/api/docs", json={"title": "  Hi  "}, headers=h).json()["title"] == "Hi"
    assert client.post("/api/docs", json={"title": "x" * 200}, headers=h).status_code == 201


def test_unknown_fields_rejected(client, people, doc):
    r = client.patch(f"/api/docs/{doc}", json={"owner_id": 99}, headers=as_user(people["bob"]))
    assert r.status_code == 422


def test_patch_partial_and_bumps_updated_at(client, people, doc):
    h = as_user(people["alice"])
    before = client.get(f"/api/docs/{doc}", headers=h).json()
    after = client.patch(f"/api/docs/{doc}", json={"content_html": "<p>new</p>"}, headers=h).json()
    assert after["title"] == "Plan" and after["content_html"] == "<p>new</p>"
    assert after["updated_at"] > before["updated_at"]


# ---------- sanitization ----------

def test_sanitizes_on_create_and_update(client, people, doc):
    h = as_user(people["alice"])
    evil = ('<p onclick="x()">ok<script>alert(1)</script></p><img src=x onerror=alert(1)>'
            '<a href="javascript:alert(1)">link</a><h2 style="color:red">T</h2>')
    clean = "<p>ok</p>link<h2>T</h2>"
    assert client.post("/api/docs", json={"content_html": evil}, headers=h).json()["content_html"] == clean
    assert client.patch(f"/api/docs/{doc}", json={"content_html": evil}, headers=h).json()["content_html"] == clean


def test_sanitizer_keeps_allowed_formatting(client, people):
    html = ("<h1>a</h1><h2>b</h2><h3>c</h3><p><strong>s</strong><em>e</em><u>u</u><br></p>"
            "<ul><li>x</li></ul><ol><li>y</li></ol><blockquote>q</blockquote><pre><code>c</code></pre>")
    r = client.post("/api/docs", json={"content_html": html}, headers=as_user(people["alice"]))
    assert r.json()["content_html"] == html


# ---------- sharing behaviour ----------

def test_share_upsert_changes_role(client, people, doc, session):
    h = as_user(people["alice"])
    r = client.post(f"/api/docs/{doc}/shares", json={"user_id": people["carol"].id, "role": "editor"}, headers=h)
    assert {s["name"]: s["role"] for s in r.json()} == {"Bob": "editor", "Carol": "editor"}
    assert len(session.exec(select(Share).where(Share.doc_id == doc)).all()) == 2
    # Carol can now edit
    assert client.patch(f"/api/docs/{doc}", json={"title": "C"}, headers=as_user(people["carol"])).status_code == 200


def test_revoke_removes_access(client, people, doc):
    h = as_user(people["alice"])
    assert client.delete(f"/api/docs/{doc}/shares/{people['bob'].id}", headers=h).status_code == 204
    assert client.get(f"/api/docs/{doc}", headers=as_user(people["bob"])).status_code == 404
    assert client.get("/api/docs", headers=as_user(people["bob"])).json()["shared"] == []
    assert client.delete(f"/api/docs/{doc}/shares/{people['bob'].id}", headers=h).status_code == 404


@pytest.mark.parametrize("payload,code", [
    ({"user_id": "SELF", "role": "viewer"}, 400),     # owner can't share with self
    ({"user_id": 999, "role": "viewer"}, 400),        # unknown user
    ({"user_id": "BOB", "role": "admin"}, 422),       # invalid role
])
def test_share_validation(client, people, doc, payload, code):
    payload = dict(payload)
    payload["user_id"] = {"SELF": people["alice"].id, "BOB": people["bob"].id}.get(payload["user_id"], payload["user_id"])
    r = client.post(f"/api/docs/{doc}/shares", json=payload, headers=as_user(people["alice"]))
    assert r.status_code == code
    assert "error" in r.json()


def test_delete_cascades_shares(client, people, doc, session):
    assert client.delete(f"/api/docs/{doc}", headers=as_user(people["alice"])).status_code == 204
    assert session.exec(select(Share).where(Share.doc_id == doc)).all() == []
    assert client.get("/api/docs", headers=as_user(people["bob"])).json()["shared"] == []
