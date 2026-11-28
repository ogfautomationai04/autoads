# Build image n8n + node Puppeteer (Chromium, font Khmer). Chay 1 lan tu thu muc goc repo:
#   powershell -ExecutionPolicy Bypass -File docker\build_image.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$dst = Join-Path $root "n8n\n8n-nodes-puppeteer"
if (-not (Test-Path $dst)) {
  git clone https://github.com/drudge/n8n-nodes-puppeteer.git $dst
  git -C $dst checkout 022209f
  git -C $dst apply (Join-Path $PSScriptRoot "n8n-nodes-puppeteer.patch")   # them font Khmer, bo script npm khi build
}
docker build -t n8n-nodes-puppeteer $dst
docker run --rm n8n-nodes-puppeteer n8n --version
