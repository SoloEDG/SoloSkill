#!/bin/sh
set -eu
root=/Users/cool/work/self-project/solo/SoloSkill
cd "$root/origin-project/jdk-067"
audit="$root/.pinru-audits/jdk-067"
run_log() {
  name=$1
  shift
  (printf 'Command: %s\n' "$*"
    rc=0
    "$@" || rc=$?
    printf 'Exit: %s\n' "$rc"
    exit "$rc") > "$audit/logs/$name.log" 2>&1
}
run_log typecheck npm run typecheck
run_log build npm run build
run_log structure node /Users/cool/.agents/skills/game-media-frontend-prompts-focused/scripts/check-cohesion.mjs .
run_log dockerConfig docker compose -p jdk-067-1207-audit config
run_log dockerBuild docker compose -p jdk-067-1207-audit build
trap 'run_log dockerDown docker compose -p jdk-067-1207-audit down' EXIT
run_log dockerUp docker compose -p jdk-067-1207-audit up -d --no-build
run_log dockerSmoke docker compose -p jdk-067-1207-audit ps
run_log browserSmoke node "$audit/browser.mjs"
