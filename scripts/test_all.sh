#!/usr/bin/env bash
set -e

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PASS=0
FAIL=0
ERRORS=()

run_suite() {
  local name="$1"
  local cmd="$2"
  local dir="$3"
  echo ""
  echo "=== $name ==="
  if (cd "$dir" && eval "$cmd"); then
    echo "✓ $name passed"
    PASS=$((PASS + 1))
  else
    echo "✗ $name FAILED"
    FAIL=$((FAIL + 1))
    ERRORS+=("$name")
  fi
}

# Check Postgres
echo "=== Checking PostgreSQL ==="
if ! pg_isready -h localhost -p 5432 -U agentobs -q 2>/dev/null; then
  echo "✗ PostgreSQL not running. Start with:"
  echo "  docker compose -f $ROOT/docker-compose.yml up -d"
  exit 1
fi
echo "✓ PostgreSQL ready"

# Backend — unit + integration + E2E
run_suite "Backend (88 tests)" \
  "DATABASE_URL=postgresql://agentobs:agentobs@localhost:5432/agentobs python -m pytest tests/ -q" \
  "$ROOT/backend"

# TypeScript SDK — unit tests
run_suite "TypeScript SDK (27 tests)" \
  "npm install --silent && npm test" \
  "$ROOT/sdk-ts"

# Dashboard — TypeScript typecheck
run_suite "Dashboard TypeScript" \
  "npm install --silent && npx tsc --noEmit" \
  "$ROOT/dashboard"

# Summary
echo ""
echo "========================================"
echo "Results: $PASS passed, $FAIL failed"
if [ ${#ERRORS[@]} -gt 0 ]; then
  echo "Failed suites:"
  for e in "${ERRORS[@]}"; do echo "  - $e"; done
  exit 1
fi
echo "All suites passed."
