#!/usr/bin/env bash
# Build image n8n + node Puppeteer (Chromium, font Khmer) tren Linux (vi du VM Google Cloud).
# Chay tu thu muc goc repo:  bash docker/build_image.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DST="$ROOT/n8n/n8n-nodes-puppeteer"
if [ ! -d "$DST" ]; then
  git clone https://github.com/drudge/n8n-nodes-puppeteer.git "$DST"
  git -C "$DST" checkout 022209f
  git -C "$DST" apply "$ROOT/docker/n8n-nodes-puppeteer.patch"   # them font Khmer, bo script npm khi build
fi
docker build -t n8n-nodes-puppeteer "$DST"
docker run --rm n8n-nodes-puppeteer n8n --version
