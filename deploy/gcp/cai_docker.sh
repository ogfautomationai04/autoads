#!/bin/bash
# Startup script cua VM: cai Docker + git (chi lam lan dau).
if ! command -v docker >/dev/null; then
  apt-get update -q
  apt-get install -yq git ca-certificates curl
  curl -fsSL https://get.docker.com | sh
fi
