#!/bin/bash
set -euo pipefail
audit="$(cd "$(dirname "$0")" && pwd)"
cd "$audit/../../origin-project/jdk-069"
log="$audit/logs"
mkdir -p "$log"
skill="/Users/cool/.agents/skills/game-media-frontend-prompts-focused"
name="pinru-jdk069"
record() {
  local file="$1"
  shift
  local status=0
  {
    printf 'Command:'
    printf ' %s' "$@"
    printf '\n'
    "$@" || status="$?"
    printf 'Exit: %s\n' "$status"
  } > "$log/$file.log" 2>&1
  return "$status"
}
cleanup() {
  record dockerDown docker compose -p "$name" down
}
record typecheck npm run typecheck
record build npm run build
record structure node "$skill/scripts/check-cohesion.mjs" .
record dockerConfig docker compose -p "$name" config
record dockerBuild docker compose -p "$name" build
trap cleanup EXIT
record dockerUp docker compose -p "$name" up -d
record dockerSmoke docker compose -p "$name" ps
for _ in {1..10}; do
  if curl -fsS http://127.0.0.1:8069/ > /dev/null; then break; fi
  sleep 1
done
curl -fsS -o /dev/null -w 'GET /: HTTP %{http_code}\n' http://127.0.0.1:8069/ >> "$log/dockerSmoke.log"
record browserSmoke node "$audit/browser.mjs"
