#!/usr/bin/env bash
# Runs `make check` and writes one evidence file per run (kernel §13, AC-ci.4).
set -uo pipefail
dir=.kernel/evidence; mkdir -p "$dir"
out="$dir/gate-$(date -u +%Y%m%dT%H%M%SZ).md"
start=$(date -u +%FT%TZ)
log=$(make check 2>&1); code=$?
{
  echo "command: make check"; echo "exit: $code"; echo "start: $start"; echo "end: $(date -u +%FT%TZ)"
  echo "tier: ${TIER:-unset}"; echo "commit: $(git rev-parse --short HEAD)"
  echo "versions: uv $(uv --version | cut -d' ' -f2), node $(node -v), pnpm $(pnpm -v), gitleaks $(gitleaks version)"
  echo '```'; echo "$log" | tail -50; echo '```'
} > "$out"
echo "$out (exit $code)"; exit $code
