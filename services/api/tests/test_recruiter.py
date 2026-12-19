"""iv-8a: recruiter session (ADR-006, AC-8.1, A-8.1 to A-8.3) and the interviews list.
Needs DATABASE_URL (a disposable database)."""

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
def app():
    os.environ.update(RECRUITER_PASSCODE_HASH=_hash(PASS))
    command.upgrade(Config("alembic.ini"), "head")
    from app.main import app as fastapi_app

    return fastapi_app


def _client(app, ip: str) -> TestClient:
    return TestClient(app, base_url=ORIGIN, headers={"X-Forwarded-For": ip})


def _login(c: TestClient, passcode: str = PASS):
    return c.post("/auth/session", json={"passcode": passcode}, headers={"Origin": ORIGIN})


def test_list_needs_session(app) -> None:  # AC-8.1
    c = _client(app, "10.0.0.1")
    assert c.get("/interviews").status_code == 401
    assert c.get("/auth/session").status_code == 401
    c.cookies.set("iv_session", "123.forged")
    assert c.get("/interviews").status_code == 401


def test_login_sets_hardened_cookie(app) -> None:  # A-8.2
    c = _client(app, "10.0.0.2")
    r = _login(c)
    assert r.status_code == 204, r.text
    sc = r.headers["set-cookie"].lower()
    for part in ("iv_session=", "httponly", "secure", "samesite=lax", "max-age=43200", "path=/"):
        assert part in sc
    assert c.get("/auth/session").status_code == 200
    assert c.get("/interviews").status_code == 200


def test_wrong_passcode_401_then_rate_limited(app) -> None:  # A-8.1
    c = _client(app, "10.0.0.3")
    codes = [_login(c, "wrong").status_code for _ in range(5)]
    assert codes == [401] * 5
    assert _login(c).status_code == 429  # even the right passcode, this minute
    assert _login(_client(app, "10.0.0.4")).status_code == 204  # other IPs unaffected


def test_logout_clears_session(app) -> None:
    c = _client(app, "10.0.0.5")
    _login(c)
    assert c.delete("/auth/session", headers={"Origin": ORIGIN}).status_code == 204
    assert c.get("/interviews").status_code == 401


def test_cross_origin_post_rejected(app) -> None:  # A-8.3
    c = _client(app, "10.0.0.6")
    _login(c)
    role = _role()
    body = {"candidate_name": "x"}
    evil = {"Origin": "https://evil.example"}
    assert c.post(f"/roles/{role}/invites", json=body, headers=evil).status_code == 403
    assert _login(_client(app, "10.0.0.7")).status_code == 204
    assert (
        c.post(f"/roles/{role}/invites", json=body, headers={"Origin": ORIGIN}).status_code == 201
    )


def test_passcode_header_no_longer_accepted(app) -> None:  # ADR-006 replaces the header
    c = _client(app, "10.0.0.8")
    r = c.post(
        f"/roles/{_role()}/invites",
        json={"candidate_name": "x"},
        headers={"X-Recruiter-Passcode": PASS},
    )
    assert r.status_code == 401


def _role(title: str = "Backend Engineer", criteria: int = 5) -> uuid.UUID:
    from tests.test_migrations import q

    role = uuid.uuid4()
    crit = "[" + ",".join(f'{{"id":"c{i}"}}' for i in range(criteria)) + "]"
    q(
        "insert into roles (id, title, jd, criteria, questions, duration_s) "
        "values (:r, :t, 'jd', cast(:c as jsonb), '[]', 900)",
        {"r": role, "t": title, "c": crit},
        commit=True,
    )
    return role


def test_interviews_list_rows(app) -> None:
    from tests.test_migrations import q

    c = _client(app, "10.0.0.9")
    _login(c)
    role = _role("Data Analyst <script>", criteria=4)
    tok = c.post(
        f"/roles/{role}/invites", json={"candidate_name": "Neha Gupta", "candidate_email": "n@x.io"}
    ).json()["token"]
    iv = q("select id from interviews where invite_token = :t", {"t": tok})[0][0]
    q(
        "update interviews set status='evaluated', started_at=now() - interval '15 min', "
        "ended_at=now(), end_reason='completed' where id = :i",
        {"i": iv},
        commit=True,
    )
    q(
        "insert into evaluations (interview_id, model, scores, weighted_score, assessed_count, decision) "
        "values (:i, 'm', '[]', 2.8, 4, 'hold')",
        {"i": iv},
        commit=True,
    )
    rows = {r["id"]: r for r in c.get("/interviews").json()["interviews"]}
    row = rows[str(iv)]
    assert row["candidate_name"] == "Neha Gupta" and row["candidate_email"] == "n@x.io"
    assert row["role_title"] == "Data Analyst <script>" and row["role_id"] == str(role)
    assert row["status"] == "evaluated" and row["end_reason"] == "completed"
    assert row["weighted_score"] == pytest.approx(2.8) and row["assessed_count"] == 4
    assert row["criteria_count"] == 4 and row["decision"] == "hold"
    assert row["started_at"] and row["ended_at"] and row["duration_s"] == pytest.approx(900, abs=5)
    assert "invite_token" not in row and "resume_text" not in row
    fresh = c.post(f"/roles/{role}/invites", json={"candidate_name": "Divya Nair"}).json()["token"]
    fid = str(q("select id from interviews where invite_token = :t", {"t": fresh})[0][0])
    frow = {r["id"]: r for r in c.get("/interviews").json()["interviews"]}[fid]
    assert (
        frow["status"] == "invited" and frow["invite_expires_at"] and frow["weighted_score"] is None
    )
