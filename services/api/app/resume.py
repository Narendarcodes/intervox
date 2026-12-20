"""Resume intake: PDF only, <= 5 MB, <= 20 pages, 5 s extraction in a killable subprocess (A-6.3)."""

import re
import subprocess
import sys

from fastapi import HTTPException

MAX_BYTES = 5 * 1024 * 1024
MAX_PAGES = 20
TIMEOUT_S = 5.0

_EMAIL = re.compile(r"\S+@\S+")
_URL = re.compile(r"(https?://\S+|www\.\S+|\b[\w-]+\.(com|in|io|dev|me|org)/\S*)", re.IGNORECASE)
_PHONE = re.compile(r"\+?\d[\d\s().-]{7,}\d")


def strip_identity(text: str, name: str) -> str:
    """Eval copy: drop emails, links, phone numbers and the candidate's name parts."""
    for rx in (_EMAIL, _URL, _PHONE):
        text = rx.sub(" ", text)
    for part in filter(None, name.split()):
        text = re.sub(rf"\b{re.escape(part)}\b", " ", text, flags=re.IGNORECASE)
    return re.sub(r"[ \t]+", " ", text).strip()


def extract(data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Resume must be 5 MB or smaller.")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(415, "Resume must be a PDF.")
    try:
        done = subprocess.run(
            [sys.executable, "-m", "app.resume"],
            input=data,
            capture_output=True,
            check=False,
            timeout=TIMEOUT_S,
        )
    except subprocess.TimeoutExpired:
        raise HTTPException(422, "We could not read this PDF.") from None
    if done.returncode != 0:
        raise HTTPException(422, "We could not read this PDF.")
    # The child writes UTF-8 explicitly (below): decoding with the platform default
    # crashed on Windows, where the child's stdout used to be cp1252.
    return done.stdout.decode("utf-8")


def _child() -> None:  # pragma: no cover - runs in the subprocess
    import io

    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(sys.stdin.buffer.read()))
    if len(reader.pages) > MAX_PAGES:
        sys.exit(2)
    text = "\n".join(p.extract_text() or "" for p in reader.pages)
    # Write UTF-8 bytes directly: sys.stdout on Windows encodes with the console
    # codepage (cp1252), which both crashes on unrepresentable chars and produces
    # bytes the parent cannot decode as UTF-8.
    sys.stdout.buffer.write(text.encode("utf-8", errors="replace"))


if __name__ == "__main__":  # pragma: no cover
    _child()
