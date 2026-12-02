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
# Ghim cung ban n8n voi may ban (du lieu n8n chuyen qua lai phai cung phien ban)
N8N_VERSION="${N8N_VERSION:-2.49.5}"
sed -i "s|^FROM n8nio/n8n:.*|FROM n8nio/n8n:${N8N_VERSION}|" "$DST/Dockerfile"
docker build -t n8n-nodes-puppeteer "$DST"
docker run --rm n8n-nodes-puppeteer n8n --version
