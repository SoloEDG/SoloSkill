#!/bin/bash
set -eu
audit="$(cd "$(dirname "$0")" && pwd)"
id="jdk-073"
base="$(cd "$audit/../../origin-project/$id" && pwd)"
skill=/Users/cool/.agents/skills/game-media-frontend-prompts-focused/scripts
port="80${id##*-0}"
project="solo-$id"
mkdir -p "$audit/logs"
cd "$base"
record() {
    log="$1"
    shift
    { printf 'Command: '; printf '%q ' "$@"; printf '\n'
      if "$@"; then printf 'Exit: 0\n'; else code="$?"; printf 'Exit: %s\n' "$code"; return "$code"; fi
    } > "$audit/logs/$log.log" 2>&1
}
record install npm ci --no-audit --no-fund
record typecheck npm run typecheck
record build npm run build
record structure node "$skill/check-cohesion.mjs" .
record dockerConfig docker compose -p "$project" config
record dockerBuild docker compose -p "$project" build
trap 'record dockerDown docker compose -p "$project" down' EXIT
record dockerUp docker compose -p "$project" up -d --no-build
record dockerSmoke sh -c 'docker compose -p "$1" ps && curl --retry 10 --retry-connrefused --retry-delay 1 --fail --silent --show-error -o /dev/null -w "HTML status %{http_code}\n" "$2"' sh "$project" "http://127.0.0.1:$port"
record browserSmoke node "$audit/browser.mjs"
