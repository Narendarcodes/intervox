# iv-6: Invite, consent, device check, strike detection (web + API)

Status: draft for owner review (Coding Kernel revision, 19 Dec 2026). Depends on: iv-2b. Design: DESIGN §32, §40–41 (c1, c2), `design/v3/c1-*.html`, `c2-*.html`.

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

## Kernel
- **Tier (preflight): C3.** Auth (invite tokens, consent gate), file upload (resume), public API. ADR-004.
- **Research:** PDF-to-text library choice needs licence + OSV check before adding (ASSUMPTION: `pypdf`, BSD; NOT VERIFIED). LiveKit server SDK token API from the installed version's docs.

### Acceptance criteria
| AC | Criterion | Proof |
|---|---|---|
| AC-6.1 | `join` returns 409 without `consent_at` (M1) | API test |
| AC-6.2 | Unknown token 404; used or expired token 410 | API test |
| AC-6.3 | Invite creation needs the recruiter session | API test |
| AC-6.4 | Resume: PDF only, ≤ 5 MB, text extracted, identity fields stripped from the eval copy | API tests |
| AC-6.5 | c2 Start stays disabled until camera and mic tracks are live; permission-denied state shown | Playwright (fake media) |
| AC-6.6 | `watchStrikes` emits on/off for tab hidden, mic lost, camera lost; not on window blur | jsdom unit tests |
| AC-6.7 | Each incident reaches the agent on data topic `incident` | Playwright + fake agent listener |
| AC-6.8 | c1 → c2 → LiveKit token works on the VPS through the SSH tunnel in a real browser | run log + screenshot |

### Threat notes and abuse cases (C3)
- A-6.1 Token guessing: tokens are ≥ 128-bit random, compared in constant time; test asserts length/entropy.
- A-6.2 Token reuse after completion: 410 (AC-6.2).
- A-6.3 Upload abuse: non-PDF, oversized, PDF bomb (page cap 20, extraction timeout 5 s): rejected, tested.
- A-6.4 Calling `join` twice: returns the same room, never a second agent dispatch.
- A-6.5 A LiveKit token is scoped to one room and identity, TTL ≤ 2 h.
- Not checked: browser-level tampering with strike reporting (a candidate can block the data message). Listed as a known limit in README.

### Tickets
1. iv-6a API invites + consent + join (AC-6.1–6.4). 2. iv-6b web c1/c2 pages (AC-6.5, 6.8). 3. iv-6c `watchStrikes` + data channel (AC-6.6, 6.7).
