#!/bin/sh
set -eu
id=$1
root=/Users/cool/work/self-project/solo/SoloSkill
cd "$root/origin-project/$id"
audit="$root/.pinru-audits/$id/logs"
run_log() {
  name=$1
  shift
  (printf 'Command: %s\n' "$*"; rc=0; "$@" || rc=$?; printf 'Exit: %s\n' "$rc"; exit "$rc") > "$audit/$name.log" 2>&1
}
run_log typecheck npm run typecheck
run_log build npm run build
run_log structure node /Users/cool/.agents/skills/game-media-frontend-prompts-high/scripts/check-cohesion.mjs .
run_log dockerConfig docker compose -p "$id-1206-audit" config
run_log dockerBuild docker compose -p "$id-1206-audit" build
run_log dockerUp docker compose -p "$id-1206-audit" up -d --no-build
run_log dockerSmoke docker compose -p "$id-1206-audit" ps
