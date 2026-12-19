"""Recruiter gate. iv-6a checks the shared passcode per request; iv-8 swaps this for the
ADR-006 session cookie (rate limit, Origin check) behind the same dependency."""

import hashlib
import hmac
import os

from fastapi import Header, HTTPException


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


def require_recruiter(x_recruiter_passcode: str | None = Header(default=None)) -> None:
    stored = os.environ.get("RECRUITER_PASSCODE_HASH", "")
    if not x_recruiter_passcode or not stored or not verify_passcode(x_recruiter_passcode, stored):
        raise HTTPException(401, "Recruiter sign-in required.")
