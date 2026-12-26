#!/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IMAGE="${TOS_MIDDLEMAN_AGENT_IMAGE:-tos-middleman-agent}"
VOLUME="${TOS_MIDDLEMAN_AGENT_HOME:-tos-middleman-agent-home}"

CREDS_TMP="$(mktemp)"
KEY_TMP="$(mktemp)"
trap 'rm -f "$CREDS_TMP" "$KEY_TMP"' EXIT

if [ -n "${CLAUDE_CREDENTIALS_FILE:-}" ]; then
  cp "$CLAUDE_CREDENTIALS_FILE" "$CREDS_TMP"
else
  security find-generic-password -s "Claude Code-credentials" -w > "$CREDS_TMP"
fi

if [ -n "${UNRESTRICTED_API_KEY:-}" ]; then
  {
    printf 'UNRESTRICTED_API_KEY=%s\n' "$UNRESTRICTED_API_KEY"
    [ -n "${UNRESTRICTED_BASE_URL:-}" ] && printf 'UNRESTRICTED_BASE_URL=%s\n' "$UNRESTRICTED_BASE_URL"
    [ -n "${UNRESTRICTED_MODELS:-}" ] && printf 'UNRESTRICTED_MODELS=%s\n' "$UNRESTRICTED_MODELS"
  } > "$KEY_TMP"
elif [ -f "$HOME/.keys/unrestricted.env" ]; then
  cp "$HOME/.keys/unrestricted.env" "$KEY_TMP"
fi

chmod 600 "$CREDS_TMP" "$KEY_TMP"

if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  docker build -f "$ROOT/container/Dockerfile" -t "$IMAGE" "$ROOT"
fi

docker run --rm -i --cap-add NET_ADMIN \
  --mount "type=bind,source=$CREDS_TMP,target=/run/claude-credentials-input.json,readonly" \
  --mount "type=bind,source=$KEY_TMP,target=/run/secret-input,readonly" \
  -v "$VOLUME:/home/node" \
  "$IMAGE" "$@"
