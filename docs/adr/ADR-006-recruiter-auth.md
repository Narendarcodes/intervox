# ADR-006: Recruiter access by shared passcode session

Status: proposed. Task: iv-8. Tier C3 (auth).

**Decision.** For the assignment demo there is one recruiter role. A shared passcode (VPS env) exchanges for an httpOnly, Secure, SameSite=Lax session cookie of 12 h, with 5 tries per minute per IP and an Origin check on state-changing POSTs.
**Not production auth.** Real SSO and per-user roles are listed under limits and the 10k design. This must be stated in the README.
