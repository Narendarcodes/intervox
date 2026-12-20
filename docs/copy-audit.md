# Copy audit — banned terms in user-facing strings

Baseline audit, 20 Dec 2026. **Read-only: nothing was changed.**

Scope: `apps/web/app` and `apps/web/lib` (`.tsx` / `.ts`), case-insensitive.
Terms: `MVP`, `mock`, `stub`, `demo`, `TODO`, `coming soon`, `wired`, `backend`,
`API`, `endpoint`, `Mistral`, `Gnani`, `LiveKit`, `latency`, `debug`.

Test files (`*.test.*`), `e2e/`, `scripts/`, `next.config.ts`, `package.json` and
`pnpm-lock.yaml` are excluded from the match list below. The raw grep across all of
`apps/web` returns 137 occurrences in 26 files; that total is dominated by the
lockfile (49) and the Playwright suites, which are not shipped to users.

## Result

**25 matches in app source — 0 are user-visible display text.**

Every match is one of: an ES import, a TypeScript type or identifier
(`ApiError`, `latency()`, `livekit_url`), a code comment, or an external font/API
URL in a `<link href>`. None is rendered to a candidate or recruiter.

| File | Line | Match | Kind |
| :--- | ---: | :--- | :--- |
| `apps/web/app/i/[token]/check/page.tsx` | 6 | `import ... from "@/lib/api"` | import |
| `apps/web/app/i/[token]/live/page.tsx` | 5 | `from "livekit-client"` | import |
| `apps/web/app/i/[token]/live/page.tsx` | 9 | `from "@/lib/api"` | import |
| `apps/web/app/i/[token]/live/page.tsx` | 71 | `r.connect(j.livekit_url, j.token)` | identifier |
| `apps/web/app/i/[token]/page.tsx` | 6 | `from "@/lib/api"` | import |
| `apps/web/app/i/[token]/page.tsx` | 47 | `e instanceof ApiError` | identifier |
| `apps/web/app/layout.tsx` | 15 | `fonts.googleapis.com` | URL in `href` |
| `apps/web/app/layout.tsx` | 16 | `api.fontshare.com` | URL in `href` |
| `apps/web/app/recruiter/interviews/[id]/page.tsx` | 7 | `import { ApiError, call }` | import |
| `apps/web/app/recruiter/interviews/[id]/page.tsx` | 10 | `latency` import | import |
| `apps/web/app/recruiter/interviews/[id]/page.tsx` | 24 | `e instanceof ApiError` | identifier |
| `apps/web/app/recruiter/interviews/[id]/page.tsx` | 31 | `const lat = latency(d.turns)` | identifier |
| `apps/web/app/recruiter/page.tsx` | 7 | `import { ApiError }` | import |
| `apps/web/app/recruiter/page.tsx` | 29 | `e instanceof ApiError` | identifier |
| `apps/web/app/recruiter/roles/new/page.tsx` | 6 | `import { ApiError }` | import |
| `apps/web/app/recruiter/roles/new/page.tsx` | 32 | `e instanceof ApiError` | identifier |
| `apps/web/lib/api.ts` | 1 | comment: `/api -> API_URL` | comment |
| `apps/web/lib/api.ts` | 10 | `Join` type with `livekit_url` | type |
| `apps/web/lib/api.ts` | 12 | `class ApiError` | identifier |
| `apps/web/lib/api.ts` | 19 | `fetch(\`/api${path}\`)` | identifier |
| `apps/web/lib/api.ts` | 21 | `new ApiError(...)` | identifier |
| `apps/web/lib/recruiter.ts` | 1 | comment: "Recruiter API (iv-8)" | comment |
| `apps/web/lib/recruiter.ts` | 2 | `import { call } from "./api"` | import |
| `apps/web/lib/scorecard.ts` | 23 | `export function latency(...)` | identifier |
| `apps/web/lib/strikes.ts` | 7 | comment: "needs no LiveKit import" | comment |

## Observations (not fixed)

1. **Response-time figures are on the recruiter scorecard**, not on a separate ops
   page. `apps/web/app/recruiter/interviews/[id]/page.tsx:73` renders
   `<h3>Response time</h3>` with Median / 95th percentile / Slowest in `ms`
   (line 13). The product rules permit ops metrics in plain words on the recruiter
   ops page only. Decide whether this block belongs there or stays on the scorecard.
2. **Process language in comments only.** `apps/web/lib/api.ts:1` and
   `apps/web/lib/recruiter.ts:1` describe the Next rewrite and ticket id `iv-8`.
   Developer-facing comments, so they are fine as they stand.
3. **Candidate surfaces are clean.** No `Mistral`, `Gnani`, `LiveKit`, `mock`,
   `demo`, `TODO` or `coming soon` text reaches the candidate screens
   (`apps/web/app/i/[token]/**`). In particular no question count is shown; the
   candidate sees "Chance N of M" for strikes and a countdown, which is a different
   thing.
