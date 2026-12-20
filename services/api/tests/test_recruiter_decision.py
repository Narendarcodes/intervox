"""AC-8.4: a decision is saved once, a second save is 409. AC-8.5: ops metrics.

Needs DATABASE_URL (a disposable database).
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
    command.upgrade(Config("alembic.ini"), "head")
    from app.main import app as fastapi_app

    with TestClient(fastapi_app, base_url=ORIGIN, headers={"X-Forwarded-For": "10.9.0.1"}) as c:
        r = c.post("/auth/session", json={"passcode": PASS}, headers={"Origin": ORIGIN})
        assert r.status_code == 204, r.text
        from tests.test_migrations import q

        role, iv = uuid.uuid4(), uuid.uuid4()
        q(
            "insert into roles (id, title, jd, criteria, questions, duration_s)"
            " values (:r, 'Backend Engineer', 'jd', cast(:c as jsonb), '[]'::jsonb, 900)",
            {
                "r": role,
                "c": '[{"id":"c1","name":"Performance","weight":2,"anchors":[]},'
                '{"id":"c2","name":"Design","weight":1,"anchors":[]}]',
            },
            commit=True,
        )
        q(
            "insert into interviews (id, role_id, candidate_name, invite_token, status,"
            " started_at, ended_at, end_reason)"
            " values (:i, :r, 'Asha Rao', :t, 'completed', now() - interval '10 min', now(),"
            " 'completed')",
            {"i": iv, "r": role, "t": "".join(["tok", str(iv)[:20]])},
            commit=True,
        )
        q(
            "insert into evaluations (interview_id, model, scores, weighted_score, assessed_count)"
            " values (:i, 'mistral-large', cast(:s as jsonb), 3.0, 1)",
            {
                "i": iv,
                "s": '[{"criterion":"c1","score":3,"confidence":"high","rationale":"ok",'
                '"evidence":[{"turn_seq":1,"quote":"batching writes"}]}]',
            },
            commit=True,
        )
        q(
            "insert into interview_metrics (interview_id, e2e_p50_ms, e2e_p95_ms, over_budget_turns,"
            " strikes) values (:i, 950, 2100, 1, 2)",
            {"i": iv},
            commit=True,
        )
        yield c, iv


def _decision(c, iv, body, origin=ORIGIN):
    return c.post(f"/interviews/{iv}/decision", json=body, headers={"Origin": origin})


def test_decision_is_saved(ctx) -> None:  # AC-8.4
    c, iv = ctx
    r = _decision(c, iv, {"decision": "advance", "note": "Strong on performance."})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["decision"] == "advance" and body["decision_note"] == "Strong on performance."

    detail = c.get(f"/interviews/{iv}").json()
    assert detail["evaluation"]["decision"] == "advance"


def test_second_decision_is_409(ctx) -> None:  # AC-8.4
    from tests.test_migrations import q

    c, _ = ctx
    iv = uuid.uuid4()
    role = uuid.uuid4()
    q(
        "insert into roles (id, title, jd, criteria, questions, duration_s)"
        " values (:r, 'Second', 'jd', '[]'::jsonb, '[]'::jsonb, 900)",
        {"r": role},
        commit=True,
    )
    q(
        "insert into interviews (id, role_id, candidate_name, invite_token, status)"
        " values (:i, :r, 'Second Cand', :t, 'completed')",
        {"i": iv, "r": role, "t": "toksecond" + str(iv)[:12]},
        commit=True,
    )
    q(
        "insert into evaluations (interview_id, model, scores) values (:i, 'm', '[]'::jsonb)",
        {"i": iv},
        commit=True,
    )
    assert _decision(c, iv, {"decision": "hold"}).status_code == 201
    assert _decision(c, iv, {"decision": "reject"}).status_code == 409


def test_decision_values_are_validated(ctx) -> None:
    from tests.test_migrations import q

    c, _ = ctx
    iv, role = uuid.uuid4(), uuid.uuid4()
    q(
        "insert into roles (id, title, jd, criteria, questions, duration_s)"
        " values (:r, 'Val', 'jd', '[]'::jsonb, '[]'::jsonb, 900)",
        {"r": role},
        commit=True,
    )
    q(
        "insert into interviews (id, role_id, candidate_name, invite_token, status)"
        " values (:i, :r, 'Val Cand', :t, 'completed')",
        {"i": iv, "r": role, "t": "tokval" + str(iv)[:12]},
        commit=True,
    )
    q(
        "insert into evaluations (interview_id, model, scores) values (:i, 'm', '[]'::jsonb)",
        {"i": iv},
        commit=True,
    )
    assert _decision(c, iv, {"decision": "hire"}).status_code == 422


def test_decision_needs_a_session(ctx) -> None:  # AC-8.1
    from app.main import app as fastapi_app

    _c, iv = ctx
    anon = TestClient(fastapi_app, base_url=ORIGIN)
    assert _decision(anon, iv, {"decision": "advance"}).status_code == 401


def test_decision_cross_origin_rejected(ctx) -> None:  # A-8.3
    c, iv = ctx
    r = _decision(c, iv, {"decision": "advance"}, origin="https://evil.example")
    assert r.status_code == 403


def test_decision_on_unknown_interview_404(ctx) -> None:
    c, _ = ctx
    assert _decision(c, uuid.uuid4(), {"decision": "advance"}).status_code == 404


def test_ops_metrics_returns_the_row(ctx) -> None:  # AC-8.5
    c, iv = ctx
    r = c.get(f"/interviews/{iv}/metrics")
    assert r.status_code == 200, r.text
    m = r.json()
    assert m["e2e_p50_ms"] == 950 and m["e2e_p95_ms"] == 2100
    assert m["over_budget_turns"] == 1 and m["strikes"] == 2


def test_ops_metrics_404_when_absent(ctx) -> None:
    from tests.test_migrations import q

    c, _ = ctx
    iv, role = uuid.uuid4(), uuid.uuid4()
    q(
        "insert into roles (id, title, jd, criteria, questions, duration_s)"
        " values (:r, 'NoMetrics', 'jd', '[]'::jsonb, '[]'::jsonb, 900)",
        {"r": role},
        commit=True,
    )
    q(
        "insert into interviews (id, role_id, candidate_name, invite_token, status)"
        " values (:i, :r, 'None', :t, 'completed')",
        {"i": iv, "r": role, "t": "toknone" + str(iv)[:12]},
        commit=True,
    )
    assert c.get(f"/interviews/{iv}/metrics").status_code == 404


def test_ops_metrics_needs_a_session(ctx) -> None:
    from app.main import app as fastapi_app

    _, iv = ctx
    anon = TestClient(fastapi_app, base_url=ORIGIN)
    assert anon.get(f"/interviews/{iv}/metrics").status_code == 401
