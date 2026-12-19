#!/usr/bin/env bash
# AC-6.8 smoke: c1 -> c2 -> LiveKit token in headless Chromium on the VPS,
# against the real API, PG16 (:55432) and the local LiveKit server. Writes run.log + PNGs to $OUT.
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; . ./.env; set +a
OUT=${OUT:-/data/home/intervox-work/ac-6.8}
mkdir -p "$OUT"
PG=${DATABASE_URL/+asyncpg/}
(cd services/api && uv run alembic upgrade head >/dev/null 2>&1)

# Throwaway recruiter passcode for this run only; never printed.
P=$(openssl rand -hex 16)
H=$(printf %s "$P" | python3 -c 'import hashlib,os,sys;s=os.urandom(16);print("scrypt$"+s.hex()+"$"+hashlib.scrypt(sys.stdin.read().encode(),salt=s,n=2**14,r=8,p=1).hex())')
ROLE=$(psql "$PG" -Atqc "insert into roles(id,title,jd,criteria,questions,duration_s) values (gen_random_uuid(),'Backend Engineer','Smoke test role','[]','[]',900) returning id")

cleanup() { pkill -f "uvicorn app.main:app --port 8010" || true; pkill -f "next dev -p 3200" || true; }
trap cleanup EXIT
(cd services/api && RECRUITER_PASSCODE_HASH="$H" nohup uv run uvicorn app.main:app --port 8010 >"$OUT/api.log" 2>&1 &)
(cd apps/web && API_URL=http://127.0.0.1:8010 nohup pnpm exec next dev -p 3200 >"$OUT/web.log" 2>&1 &)
for _ in $(seq 60); do curl -s -o /dev/null http://127.0.0.1:8010/ && break; sleep 1; done
for _ in $(seq 90); do curl -s -o /dev/null http://127.0.0.1:3200/ && break; sleep 1; done

TOK=$(curl -s -X POST -H "X-Recruiter-Passcode: $P" -H "content-type: application/json" \
  -d '{"candidate_name":"Asha Rao","candidate_email":"asha@example.com"}' \
  "http://127.0.0.1:8010/roles/$ROLE/invites" | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')
cd apps/web && node scripts/ac68.mjs http://localhost:3200 "$TOK" "$OUT" | tee "$OUT/run.log"
