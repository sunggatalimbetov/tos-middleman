FROM node:22-bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ca-certificates curl git iptables python3 python3-venv util-linux \
 && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir "mitmproxy>=11" "httpx>=0.27" "beautifulsoup4>=4.12"

RUN npm install -g @anthropic-ai/claude-code

COPY src /opt/tos-middleman/src
COPY prompts /opt/tos-middleman/prompts
COPY container/entrypoint.sh /usr/local/bin/sandbox-entrypoint

RUN chmod +x /usr/local/bin/sandbox-entrypoint \
 && mkdir -p /run/secrets

ENV NODE_OPTIONS=--use-system-ca

ENTRYPOINT ["/usr/local/bin/sandbox-entrypoint"]
CMD ["claude", "--help"]
