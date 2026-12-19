# Intervox build plan (19–20 Dec 2026)

Deadline: submit **Sun 20 Dec 2026, 20:00 IST**. Source of truth: `docs/DECISIONS.md` → `DESIGN.md` (Parts III–IV) → `specs/`.

## How every task runs (Coding Kernel v0.2 + owner rules)
Policy: `specs/KERNEL.md`. Owner rules (19 Dec 2026): **no pull request and no push to the remote until the owner says so**; all work is local commits on the VPS clone. No Docker.
1. **Classify** the task C0–C3 (preflight) and record it in the spec.
2. **Spec** `specs/iv-N-*.md` with numbered ACs, abuse cases (C3) and the ticket split; **ADR** for C3. Owner signs off the spec and ADR before code.
3. **Research** per tier: versions from lockfiles; external claims VERIFIED or ASSUMPTION; licence + OSV for new dependencies.
4. **Design** (UI tasks only): static screens in `design/v3/` with every state, approved by the owner.
5. **Tests first** on a local branch `iv-N-<slug>`: commit the failing tests.
6. **Code** the smallest change per ticket (≤ 400 changed lines) until tests pass.
7. **Gate** `make check` + secret scan; write evidence; re-classify after the diff (risk only goes up).
8. **Independent review** (fresh context: spec, ACs, diff only) for C2+, plus a security review for C3.
9. **Report** each AC as PASSED / FAILED / NOT RUN (reason) / BLOCKED (reason). Flip `tasks.json` `passes:true` only when every AC is PASSED.
10. **Hand over**: the owner decides whether to push, open a PR and merge. Retro for C3 and for any failure.

## Repo rules
- `main` protected: PR required, 1 approval (owner), status checks `web`, `python (api)`, `python (agent)` must pass, branch up to date, linear history (squash), no force-push, no deletions. Set via `gh api` after the owner approves.
- One task = one local branch, split into tickets of ≤ 400 changed lines. Push and PRs only on the owner's word.
- No secrets, binaries or generated media in git; keys only in the VPS env.
- Design artefacts: `design/v3/` (current), `design/v2/` (archived, read-only).

## Order and target times (IST)
| # | Task | Needs | Target |
|---|---|---|---|
| 1 | Specs + ADRs (kernel revision, local branch iv-specs-kernel) | owner sign-off | Sat 19 Dec 10:00 |
| 2 | iv-ci gate + secret scan (branch protection on owner's word) | spec signed off | Sat 10:30 |
| 3 | iv-5 engine + metrics math (pure, harness) | spec approved | Sat 14:00 |
| 4 | iv-2b migration 0002 | — | Sat 15:30 |
| 5 | Candidate screens c1, c2, c4 designed in `design/v3/` | — | Sat 16:30 |
| 6 | iv-6 invite, consent, device check, strikes | c1/c2 approved | Sat 21:00 |
| 7 | iv-4 voice loop | Gnani + Mistral keys | Sun 09:00 |
| 8 | iv-7 evaluation + metrics | iv-4 transcripts | Sun 12:00 |
| 9 | Recruiter screens r1–r4 designed, then iv-8 | r1–r4 approved | Sun 16:00 |
| 10 | iv-9 architecture page + README | — | Sun 17:30 |
| 11 | iv-10 rehearsal, recording, submit | owner records | Sun 20:00 |

Cut line if late (in this order): r4 ops page polish → resume claim check → Hindi → recruiter role suggestions (manual entry instead). Never cut: consent gate, strikes, barge-in, evidence-verified scores.

## Owner inputs still open
Mistral key, Gnani key (VPS env), sign-off of specs + ADR-001…007, c1/c2/c4 and r1–r4 designs, demo recording.
