# Running Intervox locally

Everything runs on your machine: Postgres and LiveKit in Docker, the API, eval
worker, agent and web natively. Production keeps LiveKit Cloud; local dev uses a
self-hosted server so no cloud account or network is involved.

## Start

```powershell
.\scripts\dev-local.ps1 up
```

That starts, in order:

| What | How | Address |
|---|---|---|
| Postgres | Docker (`intervox-db-1`) | `localhost:5432` |
| LiveKit | Docker (`intervox-livekit-1`) | `ws://localhost:7880` |
| API | native uvicorn | `127.0.0.1:8000` |
| Eval worker | native | polls `eval_jobs` |
| Agent | native | registers as `intervox` on the local LiveKit |
| Web | native next dev | `localhost:3000` |

Logs for each are in `.dev-logs/`. `.\scripts\dev-local.ps1 status` shows ports and
pids; `down` stops everything.

## Local credentials

`.env` is not committed. For local development it holds:

- `DATABASE_URL=postgresql+asyncpg://intervox:intervox@localhost:5432/intervox`
- `LIVEKIT_URL=ws://localhost:7880`, key `devkey`, secret in `docker-compose.yml`
- `WEB_ORIGIN=http://localhost:3000` (the CSRF check rejects sign-in without it)
- `RECRUITER_PASSCODE_HASH` — the hash of the recruiter passcode. For the dev value
  `testpass`, regenerate with:

  ```python
  import hashlib
  salt = b"0123456789abcdef"
  h = hashlib.scrypt(b"testpass", salt=salt, n=2**14, r=8, p=1)
  print(f"scrypt${salt.hex()}${h.hex()}")
  ```

## Create a role and an invite

```powershell
$env:DEV_PASSCODE="testpass"
python scripts/dev-invite.py --role "Backend Engineer" --name "Test Candidate" --email t@example.com
```

It prints the candidate link and the recruiter URLs.

## Testing the recruiter side first

1. Open `http://localhost:3000/recruiter/sign-in`, sign in with the passcode.
2. You land on the interviews list. "New role" opens the builder; "Draft with AI"
   fills criteria and questions from the job description (needs `LLM_API_KEY`).
3. Lock a role, create an invite link, and the candidate link is ready.
4. After a candidate finishes, the eval worker scores the interview within a few
   seconds and the row moves to "Ready to review".

The live interview room needs a real camera and microphone, so it cannot be
checked headlessly.
