"""Recruiter access (ADR-006): a shared passcode exchanges for a signed 12 h session cookie.
5 tries per minute per IP, and an Origin check on state-changing requests. Demo auth, not SSO."""

import hashlib
import hmac
import os
import time
from collections import defaultdict, deque
from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel

COOKIE = "iv_session"
TTL_S = 12 * 3600
TRIES_PER_MIN = 5
_tries: dict[str, deque[float]] = defaultdict(deque)

router = APIRouter()


def verify_passcode(passcode: str, stored: str) -> bool:
    """stored = 'scrypt$<salt hex>$<hash hex>' (RECRUITER_PASSCODE_HASH)."""
    try:
        algo, salt, want = stored.split("$")
    except ValueError:
        return False
    if algo != "scrypt":
        return False
    got = hashlib.scrypt(passcode.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1)
    return hmac.compare_digest(got.hex(), want)


def _key() -> bytes:
    """Signing key derived from the passcode hash: changing the passcode ends every session."""
    stored = os.environ.get("RECRUITER_PASSCODE_HASH", "")
    if not stored:
        raise HTTPException(401, "Recruiter sign-in required.")
    return hashlib.sha256(b"iv-session|" + stored.encode()).digest()


def _sign(exp: int) -> str:
    mac = hmac.new(_key(), str(exp).encode(), hashlib.sha256).hexdigest()
    return f"{exp}.{mac}"


def _valid(cookie: str | None) -> bool:
    if not cookie or "." not in cookie:
        return False
    exp, _ = cookie.split(".", 1)
    if not exp.isdigit() or int(exp) < time.time():
        return False
    return hmac.compare_digest(cookie, _sign(int(exp)))


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for", "")
    return fwd.split(",")[0].strip() or (request.client.host if request.client else "?")


def _same_origin(request: Request) -> bool:
    """Browsers send Origin on cross-site POSTs; scripts send none (allowed)."""
    origin = request.headers.get("origin")
    if not origin:
        return True
    host = urlsplit(origin).netloc
    hosts = {request.headers.get("x-forwarded-host", ""), request.headers.get("host", "")}
    allowed = {urlsplit(o.strip()).netloc for o in os.environ.get("WEB_ORIGIN", "").split(",")}
    return host in (hosts | allowed) - {""}


def require_recruiter(request: Request) -> None:
    if not _valid(request.cookies.get(COOKIE)):
        raise HTTPException(401, "Recruiter sign-in required.")
    if request.method not in ("GET", "HEAD", "OPTIONS") and not _same_origin(request):
        raise HTTPException(403, "Request came from another site.")


class SessionIn(BaseModel):
    passcode: str


@router.post("/auth/session", status_code=204)
def sign_in(body: SessionIn, request: Request, response: Response) -> None:
    if not _same_origin(request):
        raise HTTPException(403, "Request came from another site.")
    now, tries = time.time(), _tries[_client_ip(request)]
    while tries and tries[0] < now - 60:
        tries.popleft()
    if len(tries) >= TRIES_PER_MIN:
        raise HTTPException(429, "Too many tries. Wait a minute and try again.")
    tries.append(now)
    stored = os.environ.get("RECRUITER_PASSCODE_HASH", "")
    if not stored or not verify_passcode(body.passcode, stored):
        raise HTTPException(401, "That passcode didn't work.")
    response.set_cookie(
        COOKIE,
        _sign(int(now) + TTL_S),
        max_age=TTL_S,
        httponly=True,
        secure=True,
        samesite="lax",
        path="/",
    )


@router.get("/auth/session")
def session_status(request: Request) -> dict[str, bool]:
    require_recruiter(request)
    return {"signed_in": True}


@router.delete("/auth/session", status_code=204)
def sign_out(request: Request, response: Response) -> None:
    if not _same_origin(request):
        raise HTTPException(403, "Request came from another site.")
    response.delete_cookie(COOKIE, path="/", httponly=True, secure=True, samesite="lax")
