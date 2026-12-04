#!/bin/sh
set -eu
audit_dir="$(cd "$(dirname "$0")" && pwd)"
cd "$audit_dir/../../origin-project/jdk-060"
compose() { docker compose -p jdk-060-audit "$@"; }
cleanup() { compose down > "$audit_dir/logs/dockerCleanup.log" 2>&1; }
trap cleanup EXIT
(
  echo "Command: docker compose -p jdk-060-audit up -d"
  compose up -d
  compose ps
  compose port workspace 80
  echo "HTTP base, script, and deep-route fallback"
  curl --fail --silent --show-error --retry 5 --retry-connrefused http://127.0.0.1:8060/ > "$audit_dir/logs/container.html"
  script="$(sed -nE 's/.*src="([^"]+\.js)".*/\1/p' "$audit_dir/logs/container.html")"
  test -n "$script"
  curl --fail --silent --show-error --head "http://127.0.0.1:8060$script"
  curl --fail --silent --show-error http://127.0.0.1:8060/smoke/deep-link | cmp "$audit_dir/logs/container.html" -
  echo "Exit: 0"
) > "$audit_dir/logs/dockerSmoke.log" 2>&1
code=0
(
  echo "Command: node $audit_dir/browser.mjs http://127.0.0.1:8060"
  node "$audit_dir/browser.mjs" http://127.0.0.1:8060
) > "$audit_dir/logs/browserSmoke.log" 2>&1 || code=$?
if [ "$code" -ne 0 ]; then echo "Exit: $code" >> "$audit_dir/logs/browserSmoke.log"; fi
exit "$code"
