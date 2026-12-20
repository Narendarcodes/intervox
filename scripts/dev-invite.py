"""Create a role and an invite on the local stack, so the recruiter side can be tested.

    python scripts/dev-invite.py
    python scripts/dev-invite.py --role "Senior Backend" --name "Asha Rao" --email asha@example.com

Prints the invite URL and the recruiter sign-in URL. Needs the API on :8000 and the
passcode from RECRUITER_PASSCODE_HASH in .env (it signs in the same way the browser does).
"""

import argparse
import hashlib
import json
import os
import secrets
import sys
import urllib.error
import urllib.request

API = os.environ.get("DEV_API", "http://127.0.0.1:8000")
ORIGIN = os.environ.get("DEV_WEB", "http://localhost:3000")

DEFAULT_CRITERIA = [
    {
        "id": "c1",
        "name": "Scaling",
        "description": "Has scaled a system and can say what broke.",
        "weight": 2,
        "anchors": [],
    },
    {
        "id": "c2",
        "name": "Trade-offs",
        "description": "Names the cost of a choice, not only the benefit.",
        "weight": 1,
        "anchors": [],
    },
    {
        "id": "c3",
        "name": "Debugging",
        "description": "Describes how they found a real cause.",
        "weight": 1,
        "anchors": [],
    },
]

DEFAULT_QUESTIONS = [
    {
        "id": "q1",
        "text": "Tell me about a backend system you built and how it scaled.",
        "criteria": ["c1"],
        "weight": 1,
    },
    {
        "id": "q2",
        "text": "Describe a trade-off you made that you would make again.",
        "criteria": ["c2"],
        "weight": 1,
    },
    {
        "id": "q3",
        "text": "How do you debug a slow database query in production?",
        "criteria": ["c3"],
        "weight": 1,
    },
]


def load_env() -> dict:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = {}
    path = os.path.join(root, ".env")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    env.update({k: v for k, v in os.environ.items() if k in ("RECRUITER_PASSCODE_HASH",)})
    return env


def call(method: str, path: str, body=None, cookie: str | None = None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    req.add_header("Origin", ORIGIN)
    if cookie:
        req.add_header("Cookie", cookie)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            payload = r.read()
            return r.status, (json.loads(payload) if payload else None), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300], e.headers


def sign_in(passcode: str) -> str | None:
    status, body, headers = call("POST", "/auth/session", {"passcode": passcode})
    if status != 204:
        print(f"  sign-in failed: {status} {body}")
        return None
    raw = headers.get("set-cookie", "")
    return raw.split(";")[0] if raw else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--passcode", default=os.environ.get("DEV_PASSCODE", ""))
    ap.add_argument("--role", default="Backend Engineer")
    ap.add_argument("--name", default="Test Candidate")
    ap.add_argument("--email", default="")
    ap.add_argument("--duration", type=int, default=600)
    args = ap.parse_args()

    if not args.passcode:
        print("No passcode given. Pass --passcode, or set DEV_PASSCODE.")
        print("(It is the value you hashed into RECRUITER_PASSCODE_HASH in .env.)")
        return 2

    print(f"Signing in to {API} ...")
    cookie = sign_in(args.passcode)
    if not cookie:
        return 1
    print("  ok")

    print(f"Creating role {args.role!r} ...")
    status, role, _ = call(
        "POST",
        "/roles",
        {
            "title": args.role,
            "jd": "A role created by scripts/dev-invite.py for local testing.",
            "criteria": DEFAULT_CRITERIA,
            "questions": DEFAULT_QUESTIONS,
            "duration_s": args.duration,
        },
        cookie,
    )
    if status != 201:
        print(f"  failed: {status} {role}")
        return 1
    print(f"  role {role['id']}")

    print("Creating invite ...")
    status, inv, _ = call(
        "POST",
        f"/roles/{role['id']}/invites",
        {"candidate_name": args.name, "candidate_email": args.email or None},
        cookie,
    )
    if status != 201:
        print(f"  failed: {status} {inv}")
        return 1

    base = inv["url"].split("/i/")[0] if "/i/" in inv["url"] else ORIGIN
    token = inv["token"]
    print()
    print("  Candidate   " + f"{ORIGIN}/i/{token}")
    print("  Recruiter   " + f"{ORIGIN}/recruiter/sign-in")
    print("  Interviews  " + f"{ORIGIN}/recruiter")
    print(f"  Expires     {inv['expires_at']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
