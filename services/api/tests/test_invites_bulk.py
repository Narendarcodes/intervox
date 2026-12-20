"""POST /roles/{id}/invites/bulk: a pasted list of candidates becomes invites.

The portal pastes names and emails (from a CSV); this creates one invite per row and
returns each link. Invalid rows are reported, never silently dropped.
"""

import hashlib
import os
import uuid

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient

from alembic import command

pytestmark = pytest.mark.skipif(not os.environ.get("DATABASE_URL"), reason="no DATABASE_URL")

PASS = "demo-pass"  # gitleaks:allow (fake test value)
SALT = b"0123456789abcdef"
ORIGIN = "https://testserver"


def _hash(p: str) -> str:
    h = hashlib.scrypt(p.encode(), salt=SALT, n=2**14, r=8, p=1)
    return f"scrypt${SALT.hex()}${h.hex()}"


@pytest.fixture(scope="module")
def ctx():
    os.environ.update(RECRUITER_PASSCODE_HASH=_hash(PASS))
    os.environ["INVITE_TTL_DAYS"] = "7"
    command.upgrade(Config("alembic.ini"), "head")
    from app.main import app as fastapi_app

    with TestClient(fastapi_app, base_url=ORIGIN, headers={"X-Forwarded-For": "10.11.0.1"}) as c:
        assert (
            c.post("/auth/session", json={"passcode": PASS}, headers={"Origin": ORIGIN}).status_code
            == 204
        )
        from tests.test_migrations import q

        role = uuid.uuid4()
        q(
            "insert into roles (id, title, jd, criteria, questions, duration_s)"
            " values (:r, 'Bulk Role', 'jd', '[]'::jsonb, '[]'::jsonb, 900)",
            {"r": role},
            commit=True,
        )
        yield c, role


def _bulk(c, role, rows, origin=ORIGIN):
    return c.post(
        f"/roles/{role}/invites/bulk", json={"candidates": rows}, headers={"Origin": origin}
    )


def test_creates_one_invite_per_row(ctx) -> None:
    c, role = ctx
    r = _bulk(
        c,
        role,
        [
            {"candidate_name": "Asha Rao", "candidate_email": "asha@example.com"},
            {"candidate_name": "Ravi Kumar", "candidate_email": "ravi@example.com"},
        ],
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert len(body["invites"]) == 2
    assert {i["candidate_email"] for i in body["invites"]} == {
        "asha@example.com",
        "ravi@example.com",
    }
    assert all(i["url"].endswith(i["token"]) for i in body["invites"])
    assert body["failed"] == []


def test_link_is_live_and_carries_the_role(ctx) -> None:
    c, role = ctx
    inv = _bulk(
        c, role, [{"candidate_name": "Live One", "candidate_email": "live@example.com"}]
    ).json()["invites"][0]
    r = c.get(f"/i/{inv['token']}")
    assert r.status_code == 200
    assert r.json()["role_title"] == "Bulk Role"


def test_blank_name_is_reported_not_dropped(ctx) -> None:
    c, role = ctx
    r = _bulk(
        c,
        role,
        [
            {"candidate_name": "  ", "candidate_email": "blank@example.com"},
            {"candidate_name": "Good One", "candidate_email": "good@example.com"},
        ],
    )
    assert r.status_code == 201
    body = r.json()
    assert [i["candidate_name"] for i in body["invites"]] == ["Good One"]
    assert len(body["failed"]) == 1 and "name" in body["failed"][0]["reason"].lower()


def test_duplicate_email_in_the_same_batch_is_reported(ctx) -> None:
    c, role = ctx
    r = _bulk(
        c,
        role,
        [
            {"candidate_name": "First", "candidate_email": "dupe@example.com"},
            {"candidate_name": "Second", "candidate_email": "dupe@example.com"},
        ],
    )
    assert r.status_code == 201
    body = r.json()
    assert len(body["invites"]) == 1
    assert len(body["failed"]) == 1 and "duplicate" in body["failed"][0]["reason"].lower()


def test_empty_list_is_rejected(ctx) -> None:
    c, role = ctx
    assert _bulk(c, role, []).status_code == 422


def test_too_many_at_once_is_rejected(ctx) -> None:
    c, role = ctx
    rows = [{"candidate_name": f"C{i}", "candidate_email": f"c{i}@example.com"} for i in range(201)]
    assert _bulk(c, role, rows).status_code == 422


def test_needs_a_session(ctx) -> None:
    from app.main import app as fastapi_app

    _, role = ctx
    anon = TestClient(fastapi_app, base_url=ORIGIN)
    r = anon.post(
        f"/roles/{role}/invites/bulk",
        json={"candidates": [{"candidate_name": "X", "candidate_email": "x@example.com"}]},
        headers={"Origin": ORIGIN},
    )
    assert r.status_code == 401


def test_cross_origin_rejected(ctx) -> None:
    c, role = ctx
    r = _bulk(
        c,
        role,
        [{"candidate_name": "X", "candidate_email": "x@example.com"}],
        origin="https://evil.example",
    )
    assert r.status_code == 403


def test_unknown_role_404(ctx) -> None:
    c, _ = ctx
    r = _bulk(c, uuid.uuid4(), [{"candidate_name": "X", "candidate_email": "x@example.com"}])
    assert r.status_code == 404
