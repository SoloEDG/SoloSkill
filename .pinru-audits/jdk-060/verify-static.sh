#!/bin/sh
set -eu
audit_dir="$(cd "$(dirname "$0")" && pwd)"
cd "$audit_dir/../../origin-project/jdk-060"
run_logged() {
  target="$1"; shift
  {
    printf 'Command: %s\n' "$*"
    code=0
    "$@" || code=$?
    printf 'Exit: %s\n' "$code"
    exit "$code"
  } > "$audit_dir/logs/$target.log" 2>&1
}
(run_logged typecheck npm run typecheck)
(run_logged build npm run build)
(run_logged structure node /Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/check-cohesion.mjs .)
(run_logged dockerConfig docker compose -p jdk-060-audit config)
(run_logged dockerBuild docker compose -p jdk-060-audit build)
