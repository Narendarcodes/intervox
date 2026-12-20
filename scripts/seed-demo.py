"""Seed a demo role and one invite on the local stack, for the demo recording (spec iv-10).

    services/api/.venv/Scripts/python.exe scripts/seed-demo.py
    services/api/.venv/Scripts/python.exe scripts/seed-demo.py --name "Asha Rao" --email asha@example.com

Creates a 5-minute technical role (5 criteria, 3 questions) and one invite, then prints
the candidate link and the recruiter URLs. Needs the API on :8000 and the recruiter
passcode from env DEV_PASSCODE (default "testpass", the dev value in docs/LOCAL-DEV.md).

Modeled on scripts/dev-invite.py. Uses httpx, which is installed in the API venv
(services/api/.venv) — run it with that python, or any python that has httpx.
"""

import argparse
import os
import sys

try:
    import httpx
except ImportError:
    sys.exit(
        "httpx is required. Run with the API venv python:\n"
        "  services/api/.venv/Scripts/python.exe scripts/seed-demo.py"
    )

API = os.environ.get("DEV_API", "http://127.0.0.1:8000")
ORIGIN = os.environ.get("DEV_WEB", "http://localhost:3000")

# Demo role (spec iv-10): technical, 5 criteria, 3 questions, 5 minutes (300 s is the
# API minimum; the role builder's dropdown starts at 10 min, so the 5-min role comes
# from here). c4/c5 have no question mapped on purpose: uncovered criteria come back
# "not assessed" on the scorecard, which is part of what the demo shows.
DEMO_ROLE = {
    "title": "Backend Engineer (demo)",
    "jd": "Demo role seeded by scripts/seed-demo.py for the iv-10 recording: a short technical screen.",
    "duration_s": 300,
    "criteria": [
        {
            "id": "c1",
            "name": "System design",
            "description": "Describes a system they built, with real numbers.",
            "weight": 2,
            "anchors": [],
        },
        {
            "id": "c2",
            "name": "Debugging",
            "description": "Finds a root cause methodically, not by guessing.",
            "weight": 2,
            "anchors": [],
        },
        {
            "id": "c3",
            "name": "Trade-offs",
            "description": "Names the cost of a choice, not only the benefit.",
            "weight": 1,
            "anchors": [],
        },
        {
            "id": "c4",
            "name": "Testing",
            "description": "Says how they know their code works.",
            "weight": 1,
            "anchors": [],
        },
        {
            "id": "c5",
            "name": "Communication",
            "description": "Answers the question asked, clearly and concisely.",
            "weight": 1,
            "anchors": [],
        },
    ],
    "questions": [
        {
            "id": "q1",
            "text": "Tell me about a backend system you built and how it scaled.",
            "criteria": ["c1"],
            "weight": 1,
        },
        {
            "id": "q2",
            "text": "How do you debug a slow database query in production?",
            "criteria": ["c2"],
            "weight": 1,
        },
        {
            "id": "q3",
            "text": "Describe a trade-off you made recently that you would make again.",
            "criteria": ["c3"],
            "weight": 1,
        },
    ],
}


def call(method: str, path: str, body=None, cookie: str | None = None) -> httpx.Response:
    headers = {"Origin": ORIGIN}
    if cookie:
        # Passed manually, as in dev-invite.py: the session cookie is Secure and a
        # cookie jar may refuse to send it over plain http.
        headers["Cookie"] = cookie
    return httpx.request(method, API + path, json=body, headers=headers, timeout=15.0)


def sign_in(passcode: str) -> str | None:
    r = call("POST", "/auth/session", {"passcode": passcode})
    if r.status_code != 204:
        print(f"  sign-in failed: {r.status_code} {r.text[:300]}")
        return None
    raw = r.headers.get("set-cookie", "")
    return raw.split(";")[0] if raw else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--passcode", default=os.environ.get("DEV_PASSCODE", "testpass"))
    ap.add_argument("--role", default=DEMO_ROLE["title"])
    ap.add_argument("--name", default="Demo Candidate")
    ap.add_argument("--email", default="")
    args = ap.parse_args()

    try:
        print(f"Signing in to {API} ...")
        cookie = sign_in(args.passcode)
        if not cookie:
            return 1
        print("  ok")

        print(f"Creating role {args.role!r} (5 criteria, 3 questions, 5 min) ...")
        r = call("POST", "/roles", {**DEMO_ROLE, "title": args.role}, cookie)
        if r.status_code != 201:
            print(f"  failed: {r.status_code} {r.text[:300]}")
            return 1
        role = r.json()
        print(f"  role {role['id']}")

        print("Creating invite ...")
        r = call(
            "POST",
            f"/roles/{role['id']}/invites",
            {"candidate_name": args.name, "candidate_email": args.email or None},
            cookie,
        )
        if r.status_code != 201:
            print(f"  failed: {r.status_code} {r.text[:300]}")
            return 1
        inv = r.json()
    except httpx.HTTPError as e:
        print(f"  API not reachable at {API}: {e}")
        print("  Is the stack up? .\\scripts\\dev-local.ps1 up (Windows) or make dev (Linux).")
        return 1

    print()
    print("  Candidate   " + (inv.get("url") or f"{ORIGIN}/i/{inv['token']}"))
    print("  Recruiter   " + f"{ORIGIN}/recruiter/sign-in")
    print("  Interviews  " + f"{ORIGIN}/recruiter")
    print("  Roles       " + f"{ORIGIN}/recruiter/roles")
    print(f"  Expires     {inv['expires_at']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
