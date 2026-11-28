import pytest

from app.access import Access, Action, get_access, require_doc
from app.errors import AppError
from app.models import Document, Role, Share

from .conftest import as_user


def test_users_seeded(client):
    r = client.get("/api/users")
    assert r.status_code == 200
    assert [u["name"] for u in r.json()] == ["Alice", "Bob", "Carol"]


def test_me_requires_header(client):
    r = client.get("/api/me")
    assert r.status_code == 401
    assert r.json() == {"error": {"code": "unauthorized", "message": "Missing X-User-Id header"}}


@pytest.mark.parametrize("value", ["999", "abc", "-1"])
def test_me_unknown_user(client, value):
    r = client.get("/api/me", headers={"X-User-Id": value})
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "unauthorized"


def test_me_ok(client, users):
    r = client.get("/api/me", headers=as_user(users["bob"]))
    assert r.status_code == 200
    assert r.json()["name"] == "Bob"


def test_unknown_api_route_uses_error_shape(client):
    r = client.get("/api/nope")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"


@pytest.fixture
def doc_with_shares(session, users):
    """Alice owns; Bob is editor; Carol is viewer."""
    doc = Document(owner_id=users["alice"].id, title="T")
    session.add(doc)
    session.commit()
    session.refresh(doc)
    session.add(Share(doc_id=doc.id, user_id=users["bob"].id, role=Role.editor))
    session.add(Share(doc_id=doc.id, user_id=users["carol"].id, role=Role.viewer))
    session.commit()
    return doc


def test_get_access_roles(session, users, doc_with_shares):
    d = doc_with_shares
    assert get_access(session, d, users["alice"]) is Access.owner
    assert get_access(session, d, users["bob"]) is Access.editor
    assert get_access(session, d, users["carol"]) is Access.viewer


def test_get_access_none(session, users):
    doc = Document(owner_id=users["alice"].id, title="private")
    session.add(doc)
    session.commit()
    assert get_access(session, doc, users["bob"]) is None


# (user, action) -> expected status (None = allowed)
MATRIX = {
    ("alice", Action.read): None, ("alice", Action.edit): None, ("alice", Action.manage): None,
    ("bob", Action.read): None, ("bob", Action.edit): None, ("bob", Action.manage): 403,
    ("carol", Action.read): None, ("carol", Action.edit): 403, ("carol", Action.manage): 403,
}


@pytest.mark.parametrize("who,action", list(MATRIX))
def test_require_doc_matrix(session, users, doc_with_shares, who, action):
    expected = MATRIX[(who, action)]
    if expected is None:
        doc, _ = require_doc(session, doc_with_shares.id, users[who], action)
        assert doc.id == doc_with_shares.id
    else:
        with pytest.raises(AppError) as e:
            require_doc(session, doc_with_shares.id, users[who], action)
        assert e.value.status_code == expected


def test_require_doc_stranger_and_missing_are_404(session, users):
    doc = Document(owner_id=users["alice"].id, title="private")
    session.add(doc)
    session.commit()
    for doc_id in (doc.id, 12345):
        with pytest.raises(AppError) as e:
            require_doc(session, doc_id, users["bob"], Action.read)
        assert e.value.status_code == 404
