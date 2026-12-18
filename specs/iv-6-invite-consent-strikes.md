# iv-6: Invite, consent, device check, strike detection (web + API)

Status: draft for owner review. Depends on: iv-2b. Design: DESIGN §32, §40–41 (c1, c2), `design/v3/c1-*.html`, `c2-*.html`.

## Goal
A candidate opens an invite link, reads the disclosure and integrity rules, consents, uploads a resume, passes a camera + mic check, and only then gets a LiveKit token. The browser reports strike incidents.

## Interface
API (`app/routes/invites.py`):
- `POST /roles/{id}/invites` → `{token, url}` (recruiter passcode).
- `GET /i/{token}` → public role metadata, rules text, status; 404 unknown, 410 used/expired.
- `POST /i/{token}/consent` `{agreed: true, resume?: file}` → stores `consent_at`, resume text (PDF → text, identity fields stripped for eval).
- `POST /i/{token}/join` → `{livekit_url, token, room}`; **409 without `consent_at` (M1)**; dispatches the agent.
Web: `/i/[token]` (c1), `/i/[token]/check` (c2), `lib/strikes.ts`:
- `watchStrikes(room, send)`: `visibilitychange` → `tab_hidden` on/off; track `ended`/`mute` and permission changes → `mic_lost` / `camera_lost` on/off; sends `{"kind","on","t"}` on data topic `incident`.
- `control` topic: `repeat`, `end`.

## done_when
`join` returns 409 without consent (API test); c1 → c2 → token works on the VPS through the SSH tunnel with a real browser; each incident kind reaches the agent as a data message (Playwright test with a fake media stream).

## Tests (first)
- API: consent gate 409/200, 410 on reuse, resume identity stripping, passcode required for invite creation.
- Web unit: `watchStrikes` emits on/off for each trigger (jsdom with mocked tracks); does not fire on window blur.
- Playwright: c1 consent required, c2 Start disabled until both tracks live, permission-denied state.
