#!/bin/sh
set -eu
id=$1
port=$2
audit="/Users/cool/work/self-project/solo/SoloSkill/.pinru-audits/$id/logs"
container="${id}-1206-audit"
{
  printf 'Command: docker compose ps; curl home, built asset, and fallback route on 127.0.0.1:%s\n' "$port"
  docker compose -p "$id-1206-audit" ps
  home=$(curl -fsS "http://127.0.0.1:$port/")
  asset=$(printf '%s' "$home" | sed -nE 's/.*src="([^"]*\.js)".*/\1/p')
  test -n "$asset"
  printf 'home HTTP 200\nasset %s HTTP ' "$asset"
  curl -fsS -o /dev/null -w '%{http_code}\n' "http://127.0.0.1:$port$asset"
  printf 'home route body bytes '; printf '%s' "$home" | wc -c
  printf 'deep route HTTP '
  curl -fsS -o /dev/null -w '%{http_code}\n' "http://127.0.0.1:$port/deep-link"
  echo "$home" | grep -q 'root'
  printf 'Expected named service container: %s\n' "$container"
  printf 'Exit: 0\n'
} > "$audit/dockerSmoke.log" 2>&1
docker compose -p "$id-1206-audit" down > "$audit/dockerDown.log" 2>&1
