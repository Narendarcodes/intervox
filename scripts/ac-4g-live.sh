#!/usr/bin/env bash
# iv-4g live run: migrate, API :8000, worker :8091, a role with 2 questions, invite + consent,
# then the candidate client (scripts/ac-4g/candidate.py) talks to the real agent.
# Usage: scripts/ac-4g-live.sh setup | run.  Evidence in $OUT. Keys stay in .env.
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; . ./.env; set +a
OUT=${OUT:-/data/home/intervox-work/ac-4g}
API=http://127.0.0.1:8000
mkdir -p "$OUT"
export WORKER_CMD="cd $PWD/services/agent && set -a && . ../../.env && set +a && AGENT_HTTP_PORT=8091 exec uv run python -m agent.main start >> $OUT/worker.log 2>&1 < /dev/null"

if [ "${1:-}" = setup ]; then
  PG=${DATABASE_URL/+asyncpg/}
  (cd services/api && uv run alembic upgrade head >/dev/null 2>&1) && echo "alembic: head"
  [ -f "$OUT/audio/a2.wav" ] || (cd services/agent && uv run python ../../scripts/ac-4g/gen_audio.py "$OUT/audio")
  if ! curl -s -o /dev/null "$API/"; then
    P=$(openssl rand -hex 16)  # throwaway recruiter passcode, kept outside the repo
    (umask 077; printf %s "$P" > "$OUT/.passcode")
    H=$(printf %s "$P" | python3 -c 'import hashlib,os,sys;s=os.urandom(16);print("scrypt$"+s.hex()+"$"+hashlib.scrypt(sys.stdin.read().encode(),salt=s,n=2**14,r=8,p=1).hex())')
    (cd services/api && RECRUITER_PASSCODE_HASH="$H" nohup setsid uv run uvicorn app.main:app \
      --host 127.0.0.1 --port 8000 > "$OUT/api.log" 2>&1 < /dev/null &)
  fi
  pgrep -f "agent.main start" > /dev/null || (nohup setsid bash -c "$WORKER_CMD" > /dev/null 2>&1 &)
  for _ in $(seq 60); do curl -s -o /dev/null "$API/" && break; sleep 1; done
  for _ in $(seq 60); do grep -q "registered worker" "$OUT/worker.log" 2>/dev/null && break; sleep 1; done
  grep -q "registered worker" "$OUT/worker.log" && echo "worker: registered" || echo "worker: NOT registered"
  QS='[{"id":"q1","text":"Tell me about a backend system you built and how you scaled it.","criteria":["scaling","tradeoffs"]},{"id":"q2","text":"How do you debug a slow database query in production?","criteria":["diagnosis","indexing"]}]'
  ROLE=$(psql "$PG" -Atqc "insert into roles(id,title,jd,criteria,questions,duration_s) values (gen_random_uuid(),'Backend Engineer','Live run role','[]','$QS',600) returning id")
  TOK=$(curl -s -X POST -H "X-Recruiter-Passcode: $(cat "$OUT/.passcode")" -H "content-type: application/json" \
    -d '{"candidate_name":"Asha Rao"}' "$API/roles/$ROLE/invites" | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')
  curl -s -X POST -F agreed=true "$API/i/$TOK/consent" > /dev/null && echo "consent: ok"
  printf %s "$TOK" > "$OUT/token"
elif [ "${1:-}" = run ]; then
  cd services/agent && exec uv run python ../../scripts/ac-4g/candidate.py "$OUT" "$API" "$(cat "$OUT/token")"
fi
