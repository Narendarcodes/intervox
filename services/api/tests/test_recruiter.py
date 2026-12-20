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


# --- iv-8b: roles (create, list) and the interview detail -------------------------------

CRIT = [
    {"id": "scaling", "name": "Scaling", "weight": 2, "anchors": ["a1", "a2", "a3", "a4"]},
    {
        "id": "tradeoffs",
        "name": "Trade-offs",
        "description": "Says what was given up.",
        "weight": 1,
        "anchors": [],
    },
    {"id": "debugging", "name": "Debugging", "weight": 1, "anchors": ["a1"]},
]
QS = [
    {
        "id": "q1",
        "text": "How did you scale it?",
        "criteria": ["scaling", "tradeoffs"],
        "weight": 2,
    },
    {"id": "q2", "text": "Debug a slow query.", "criteria": ["debugging"], "weight": 1},
]
ROLE = {"title": "Backend Engineer", "jd": "Build APIs.", "criteria": CRIT, "questions": QS,
        "duration_s": 900}  # fmt: skip


def _signed(app, ip: str) -> TestClient:
    c = _client(app, ip)
    assert _login(c).status_code == 204
    return c


def test_roles_need_session(app) -> None:
    c = _client(app, "10.0.1.1")
    assert c.get("/roles").status_code == 401
    assert c.post("/roles", json=ROLE).status_code == 401
    assert c.get(f"/interviews/{uuid.uuid4()}").status_code == 401


def test_create_role_then_list_and_invite(app) -> None:
    c = _signed(app, "10.0.1.2")
    r = c.post("/roles", json=ROLE, headers={"Origin": ORIGIN})
    assert r.status_code == 201, r.text
    rid = r.json()["id"]
    roles = {x["id"]: x for x in c.get("/roles").json()["roles"]}
    got = roles[rid]
    assert got["title"] == "Backend Engineer" and got["duration_s"] == 900
    assert [q["id"] for q in got["questions"]] == ["q1", "q2"]
    assert got["criteria"][0]["weight"] == 2 and got["created_at"]
    assert "passcode_hash" not in got
    assert got["criteria"][1]["description"] == "Says what was given up."
    inv = c.post(f"/roles/{rid}/invites", json={"candidate_name": "Asha Rao"})
    assert inv.status_code == 201 and inv.json()["url"].endswith("/i/" + inv.json()["token"])
    assert inv.json()["expires_at"] > got["created_at"]


def test_create_role_cross_origin_rejected(app) -> None:
    c = _signed(app, "10.0.1.3")
    assert (
        c.post("/roles", json=ROLE, headers={"Origin": "https://evil.example"}).status_code == 403
    )


@pytest.mark.parametrize(
    "patch",
    [
        {"title": " "},
        {"criteria": CRIT[:2]},  # PRD: 3 to 5 criteria
        {"criteria": CRIT + CRIT[:1] * 3},
        {"criteria": [*CRIT[:2], {**CRIT[2], "weight": 0}]},
        {"criteria": [*CRIT[:2], {**CRIT[2], "anchors": ["a"] * 5}]},
        {"criteria": [*CRIT[:2], {**CRIT[2], "id": "scaling"}]},  # duplicate id
        {"questions": []},
        {"questions": [{**QS[0], "criteria": ["nope"]}]},  # unknown criterion
        {"questions": [QS[0], {**QS[1], "id": "q1"}]},  # duplicate id
        {"questions": [{**QS[0], "text": ""}]},
        {"duration_s": 60},
        {"duration_s": 7200},
    ],
)
def test_create_role_validation(app, patch) -> None:
    c = _signed(app, f"10.0.2.{abs(hash(str(patch))) % 250}")
    assert c.post("/roles", json={**ROLE, **patch}).status_code == 422


def test_get_update_delete_role(app) -> None:  # ADR-6: full edit anytime
    c = _signed(app, "10.0.1.6")
    rid = c.post("/roles", json=ROLE, headers={"Origin": ORIGIN}).json()["id"]
    got = c.get(f"/roles/{rid}")
    assert got.status_code == 200 and got.json()["title"] == "Backend Engineer"
    changed = {**ROLE, "title": "Platform Engineer", "duration_s": 1200}
    r = c.put(f"/roles/{rid}", json=changed, headers={"Origin": ORIGIN})
    assert r.status_code == 200, r.text
    assert r.json()["title"] == "Platform Engineer" and r.json()["duration_s"] == 1200
    assert c.get(f"/roles/{rid}").json()["title"] == "Platform Engineer"
    assert c.delete(f"/roles/{rid}", headers={"Origin": ORIGIN}).status_code == 204
    assert c.get(f"/roles/{rid}").status_code == 404


def test_role_edit_delete_need_session_and_404(app) -> None:
    anon = _client(app, "10.0.1.7")
    rid = uuid.uuid4()
    assert anon.get(f"/roles/{rid}").status_code == 401
    assert anon.put(f"/roles/{rid}", json=ROLE).status_code == 401
    assert anon.delete(f"/roles/{rid}").status_code == 401
    c = _signed(app, "10.0.1.8")
    assert c.get(f"/roles/{rid}").status_code == 404
    assert c.put(f"/roles/{rid}", json=ROLE, headers={"Origin": ORIGIN}).status_code == 404
    assert c.delete(f"/roles/{rid}", headers={"Origin": ORIGIN}).status_code == 404


def test_update_role_validation(app) -> None:
    c = _signed(app, "10.0.1.9")
    rid = c.post("/roles", json=ROLE, headers={"Origin": ORIGIN}).json()["id"]
    bad = c.put(f"/roles/{rid}", json={**ROLE, "questions": []}, headers={"Origin": ORIGIN})
    assert bad.status_code == 422
    assert c.get(f"/roles/{rid}").json()["title"] == "Backend Engineer"  # untouched


def test_delete_role_with_interviews_409(app) -> None:
    """The FK cascades: deleting a used role would wipe its interviews and scorecards."""
    c = _signed(app, "10.0.1.10")
    rid = c.post("/roles", json=ROLE, headers={"Origin": ORIGIN}).json()["id"]
    inv = c.post(f"/roles/{rid}/invites", json={"candidate_name": "Asha Rao"})
    assert inv.status_code == 201
    assert c.delete(f"/roles/{rid}", headers={"Origin": ORIGIN}).status_code == 409
    assert c.get(f"/roles/{rid}").status_code == 200  # untouched


def test_interview_detail(app) -> None:
    from tests.test_migrations import q

    c = _signed(app, "10.0.1.4")
    rid = c.post("/roles", json=ROLE).json()["id"]
    tok = c.post(f"/roles/{rid}/invites", json={"candidate_name": "Ravi K"}).json()["token"]
    iv = q("select id from interviews where invite_token = :t", {"t": tok})[0][0]
    q(
        "update interviews set status='completed', started_at=now() - interval '10 min', "
        "ended_at=now(), end_reason='ended_integrity', resume_text='secret cv' where id = :i",
        {"i": iv},
        commit=True,
    )
    for seq, who, text in [(2, "candidate", "I sharded it."), (1, "agent", "How did you scale?")]:
        q(
            "insert into turns (interview_id, seq, speaker, text, q_index, interrupted) "
            "values (:i, :s, :w, :t, 0, :x)",
            {"i": iv, "s": seq, "w": who, "t": text, "x": seq == 2},
            commit=True,
        )
    tid = q("select id from turns where interview_id = :i and seq = 2", {"i": iv})[0][0]
    q(
        "insert into turn_metrics (turn_id, e2e_ms, stt_ms, llm_ttft_ms, tts_ttfb_ms) "
        "values (:t, 950, 200, 400, 300)",
        {"t": tid},
        commit=True,
    )
    for kind in ("strike_tab_hidden", "strike_fixed", "reconnect"):
        q(
            "insert into session_events (interview_id, kind, detail) values (:i, :k, '{\"n\": 1}')",
            {"i": iv, "k": kind},
            commit=True,
        )
    d = c.get(f"/interviews/{iv}").json()
    assert d["interview"]["candidate_name"] == "Ravi K"
    assert d["interview"]["status"] == "completed"
    assert d["interview"]["end_reason"] == "ended_integrity"
    assert d["interview"]["role_title"] == "Backend Engineer"
    assert d["interview"]["duration_s"] == pytest.approx(600, abs=5)
    assert [t["seq"] for t in d["turns"]] == [1, 2]
    assert d["turns"][1]["interrupted"] is True and d["turns"][1]["text"] == "I sharded it."
    assert d["turns"][1]["metrics"]["e2e_ms"] == 950 and d["turns"][0]["metrics"] is None
    assert [e["kind"] for e in d["session_events"]] == [
        "strike_tab_hidden",
        "strike_fixed",
        "reconnect",
    ]
    assert d["strikes"] == 1
    assert d["evaluation"] is None
    flat = str(d)
    assert "secret cv" not in flat and tok not in flat


def test_interview_detail_404(app) -> None:
    c = _signed(app, "10.0.1.5")
    assert c.get(f"/interviews/{uuid.uuid4()}").status_code == 404
    assert c.get("/interviews/not-a-uuid").status_code == 422
