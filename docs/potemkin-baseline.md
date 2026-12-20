## Potemkin Real-Code Audit — **66/100 (POTEMKIN ALERT)**

- **Files scanned:** 87
- **Wire graph:** 12 backend routes, 1 client calls
- **Findings:** 0 critical, 2 high, 4 medium, 0 low

| Severity | Rule | Location | Finding |
| :--- | :--- | :--- | :--- |
| `HIGH` | `POT005` | `.agents/skills/potemkin/scripts/potemkin.py:365` | Broad silent `except ...: pass` swallows runtime errors on multi-step block. |
| `HIGH` | `POT005` | `.claude/skills/potemkin/scripts/potemkin.py:365` | Broad silent `except ...: pass` swallows runtime errors on multi-step block. |
| `MEDIUM` | `POT013` | `scripts/ac-4g/candidate.py:160` | Required env var `WORKER_CMD` is missing from `.env.example`. |
| `MEDIUM` | `POT009` | `services/api/app/routes/invites.py:70` | Backend route `GET /i/{token}` has no matching frontend or test references. |
| `MEDIUM` | `POT009` | `services/api/app/routes/invites.py:83` | Backend route `POST /i/{token}/consent` has no matching frontend or test references. |
| `MEDIUM` | `POT009` | `services/api/app/routes/invites.py:106` | Backend route `POST /i/{token}/join` has no matching frontend or test references. |
