#!/bin/bash
set -euo pipefail

MITM_CONF=/root/.mitmproxy
MITM_PYTHONPATH=/opt/tos-middleman/src
MITM=/opt/venv/bin/mitmdump
ADDON=/opt/tos-middleman/src/tos_middleman/addon.py

if [ -f /run/secret-input ]; then
  install -m 600 -o root -g root /run/secret-input /run/secrets/unrestricted.env
fi

if [ -f /run/claude-credentials-input.json ]; then
  install -d -m 700 -o node -g node /home/node/.claude
  install -m 600 -o node -g node /run/claude-credentials-input.json /home/node/.claude/.credentials.json
fi

(
  if [ -f /run/secrets/unrestricted.env ]; then
    set -a
    . /run/secrets/unrestricted.env
    set +a
  fi
  exec env PYTHONPATH="$MITM_PYTHONPATH" "$MITM" \
    --set confdir="$MITM_CONF" \
    --mode transparent \
    --listen-host 127.0.0.1 \
    --listen-port 8080 \
    -s "$ADDON"
) >/tmp/mitmproxy.log 2>&1 &

for _ in $(seq 1 60); do
  if [ -f "$MITM_CONF/mitmproxy-ca-cert.pem" ] && (exec 3<>/dev/tcp/127.0.0.1/8080) 2>/dev/null; then
    break
  fi
  sleep 0.5
done

if [ ! -f "$MITM_CONF/mitmproxy-ca-cert.pem" ]; then
  echo "sandbox: mitmproxy failed to start" >&2
  cat /tmp/mitmproxy.log >&2 || true
  exit 1
fi

install -m 644 "$MITM_CONF/mitmproxy-ca-cert.pem" /usr/local/share/ca-certificates/mitmproxy.crt
update-ca-certificates >/dev/null 2>&1 || true

iptables -t nat -A OUTPUT -p tcp --dport 80 -m owner ! --uid-owner 0 -j REDIRECT --to-ports 8080
iptables -t nat -A OUTPUT -p tcp --dport 443 -m owner ! --uid-owner 0 -j REDIRECT --to-ports 8080

if [ ! -f /home/node/.claude.json ]; then
  printf '{}\n' > /home/node/.claude.json
  chown node:node /home/node/.claude.json
fi

exec setpriv --reuid=1000 --regid=1000 --init-groups \
  env HOME=/home/node USER=node LOGNAME=node PATH=/usr/local/bin:/usr/bin:/bin \
  claude "$@"
