"""iv-6a: invites, consent gate, join (AC-6.1 to AC-6.4, A-6.1 to A-6.5). Needs DATABASE_URL."""

import base64
import hashlib
import json
import os
import uuid

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient

from alembic import command

pytestmark = pytest.mark.skipif(not os.environ.get("DATABASE_URL"), reason="no DATABASE_URL")

PASS = "demo-pass"
SALT = b"0123456789abcdef"


def _hash(p: str) -> str:
    h = hashlib.scrypt(p.encode(), salt=SALT, n=2**14, r=8, p=1)
    return f"scrypt${SALT.hex()}${h.hex()}"


def make_pdf(text: str, pages: int = 1, font_encoding: str = "") -> bytes:
    """Smallest valid PDF with `text` on each page (Helvetica)."""
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", ""]
    kids = []
    for i in range(pages):
        page_no, content_no = 3 + 2 * i, 4 + 2 * i
        kids.append(f"{page_no} 0 R")
        stream = f"BT /F1 12 Tf 20 700 Td ({text}) Tj ET"
        objs.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {content_no} 0 R "
            f"/Resources << /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica{font_encoding} >> >> >> >>"
        )
        objs.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {pages} >>"
    out, offsets = b"%PDF-1.4\n", []
    for n, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{n} 0 obj\n{body}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return out


class FakeDispatcher:
    def __init__(self) -> None:
        self.calls: list[str] = []

    async def dispatch(self, room: str, metadata: dict) -> None:
        self.calls.append(room)


@pytest.fixture(scope="module")
def ctx():
    os.environ.update(
        RECRUITER_PASSCODE_HASH=_hash(PASS),
        LIVEKIT_URL="wss://lk.test",
        LIVEKIT_API_KEY="k",
        LIVEKIT_API_SECRET="s" * 32,
    )
    command.upgrade(Config("alembic.ini"), "head")
    from app.livekit import get_dispatcher
    from app.main import app

    fake = FakeDispatcher()
    app.dependency_overrides[get_dispatcher] = lambda: fake
    with TestClient(app, base_url="https://testserver") as client:
        assert client.post("/auth/session", json={"passcode": PASS}).status_code == 204
        from tests.test_migrations import q

        role = uuid.uuid4()
        q(
            "insert into roles (id, title, jd, criteria, questions, duration_s) "
            "values (:r, 'Backend Engineer', 'jd', '[]', '[]', 900)",
            {"r": role},
            commit=True,
        )
        yield client, role, fake
    app.dependency_overrides.clear()


def _invite(client, role, name="Asha Rao"):
    r = client.post(
        f"/roles/{role}/invites",
        json={"candidate_name": name, "candidate_email": "asha@example.com"},
    )
    assert r.status_code == 201, r.text
    return r.json()["token"]


def test_invite_needs_recruiter_session(ctx) -> None:  # AC-6.3, now via ADR-006 session
    client, role, _ = ctx
    body = {"candidate_name": "x"}
    anon = TestClient(client.app, base_url="https://testserver")
    assert anon.post(f"/roles/{role}/invites", json=body).status_code == 401
    ok = client.post(f"/roles/{role}/invites", json=body)
    assert ok.status_code == 201 and ok.json()["url"].endswith(ok.json()["token"])


def test_token_is_128_bit_urlsafe(ctx) -> None:  # A-6.1
    client, role, _ = ctx
    tok = _invite(client, role)
    assert len(base64.urlsafe_b64decode(tok + "=" * (-len(tok) % 4))) >= 16


def test_unknown_404_and_metadata(ctx) -> None:  # AC-6.2
    client, role, _ = ctx
    assert client.get("/i/nope-not-a-token").status_code == 404
    r = client.get(f"/i/{_invite(client, role)}")
    assert r.status_code == 200
    body = r.json()
    assert body["role_title"] == "Backend Engineer" and body["status"] == "invited"
    assert body["rules"] and "candidate_email" not in body


def test_used_and_expired_410(ctx) -> None:  # AC-6.2, A-6.2
    from tests.test_migrations import q

    client, role, _ = ctx
    used, old = _invite(client, role), _invite(client, role)
    q("update interviews set status='completed' where invite_token=:t", {"t": used}, commit=True)
    q(
        "update interviews set state = jsonb_set(state, '{invite_expires_at}', "
        "'\"2000-01-01T00:00:00+00:00\"') where invite_token=:t",
        {"t": old},
        commit=True,
    )
    for tok in (used, old):
        assert client.get(f"/i/{tok}").status_code == 410
        assert client.post(f"/i/{tok}/join").status_code == 410


def test_join_409_until_consent_then_once(ctx) -> None:  # AC-6.1, A-6.4, A-6.5
    client, role, fake = ctx
    tok = _invite(client, role)
    assert client.post(f"/i/{tok}/join").status_code == 409
    assert client.post(f"/i/{tok}/consent", data={"agreed": "false"}).status_code == 422
    assert client.post(f"/i/{tok}/consent", data={"agreed": "true"}).status_code == 200
    first = client.post(f"/i/{tok}/join")
    second = client.post(f"/i/{tok}/join")
    assert first.status_code == second.status_code == 200
    assert first.json()["room"] == second.json()["room"]
    assert fake.calls.count(first.json()["room"]) == 1
    claims = json.loads(base64.urlsafe_b64decode(first.json()["token"].split(".")[1] + "=="))
    assert claims["video"]["room"] == first.json()["room"] and claims["video"]["roomJoin"]
    assert claims["exp"] - claims["nbf"] <= 2 * 3600


def test_resume_extracted_and_identity_stripped(ctx) -> None:  # AC-6.4
    from tests.test_migrations import q

    client, role, _ = ctx
    tok = _invite(client, role, name="Asha Rao")
    pdf = make_pdf("Asha Rao asha.rao@mail.com +91 98765 43210 linkedin.com/in/asha Python Kafka")
    r = client.post(
        f"/i/{tok}/consent",
        data={"agreed": "true"},
        files={"resume": ("cv.pdf", pdf, "application/pdf")},
    )
    assert r.status_code == 200, r.text
    (text,) = q("select resume_text from interviews where invite_token=:t", {"t": tok})[0]
    assert "Python Kafka" in text
    for leak in ("Asha", "Rao", "@", "98765", "linkedin"):
        assert leak not in text


@pytest.mark.parametrize(
    "name,data,ctype,code",
    [
        ("cv.txt", b"plain text", "text/plain", 415),
        ("cv.pdf", b"%PDF-1.4\n" + b"0" * (5 * 1024 * 1024), "application/pdf", 413),
        ("cv.pdf", make_pdf("x", pages=21), "application/pdf", 422),
    ],
)
def test_resume_abuse_rejected(ctx, name, data, ctype, code) -> None:  # AC-6.4, A-6.3
    client, role, _ = ctx
    tok = _invite(client, role)
    r = client.post(
        f"/i/{tok}/consent", data={"agreed": "true"}, files={"resume": (name, data, ctype)}
    )
    assert r.status_code == code
    assert client.post(f"/i/{tok}/join").status_code == 409  # nothing stored


def test_resume_extraction_timeout(ctx, monkeypatch) -> None:  # A-6.3
    from app import resume

    client, role, _ = ctx
    monkeypatch.setattr(resume, "TIMEOUT_S", 0.001)
    tok = _invite(client, role)
    r = client.post(
        f"/i/{tok}/consent",
        data={"agreed": "true"},
        files={"resume": ("cv.pdf", make_pdf("hello"), "application/pdf")},
    )
    assert r.status_code == 422


def test_resume_extract_round_trips_non_ascii() -> None:
    """Regression (Windows): the child wrote stdout in the console codepage (cp1252) and the
    parent decoded UTF-8, so non-ASCII PDF text either killed the child (chars outside
    cp1252) or crashed the parent's decode (an en-dash is byte 0x96 in cp1252) -> 500 on
    consent. The byte swap keeps the stream length identical, so the PDFs stay valid."""
    from app.resume import extract

    # en-dash via WinAnsiEncoding: cp1252 byte 0x96, invalid UTF-8 -> parent decode crash
    pdf = make_pdf(
        "I led the migration - scale", font_encoding=" /Encoding /WinAnsiEncoding"
    ).replace(b" - ", b" \x96 ")
    assert "migration \u2013 scale" in extract(pdf)
    # raw byte 0x96 with no font encoding: extracts as U+0096, unrepresentable in cp1252
    # -> child crash before the fix
    pdf2 = make_pdf("I led the migration - scale").replace(b" - ", b" \x96 ")
    assert "migration" in extract(pdf2)
