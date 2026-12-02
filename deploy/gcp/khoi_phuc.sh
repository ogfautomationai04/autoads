#!/usr/bin/env bash
# Chay TREN VM sau khi trien_khai.ps1 chep /tmp/n8n_data.tgz, /tmp/output.tgz, /tmp/env len.
# Khoi phuc du lieu n8n (workflow, credential, tai khoan) + thu muc output, roi bat n8n.
set -euo pipefail
cd "$HOME/autoads/n8n"
sudo docker compose -f docker-compose.gcp.yml down 2>/dev/null || true
sudo mv /tmp/env .env && sudo chown "$(id -u):$(id -g)" .env && chmod 600 .env
sudo tar xzf /tmp/output.tgz
sudo docker volume create n8n_n8n_data >/dev/null
sudo docker run --rm --user root --entrypoint sh -v n8n_n8n_data:/d -v /tmp:/i n8n-nodes-puppeteer \
  -c 'rm -rf /d/* /d/.[!.]* 2>/dev/null; tar xzf /i/n8n_data.tgz -C /d && chown -R 1000:1000 /d'
sudo chown -R 1000:1000 output
sudo rm -f /tmp/n8n_data.tgz /tmp/output.tgz
sudo docker compose -f docker-compose.gcp.yml up -d
for i in $(seq 1 40); do curl -fsS http://127.0.0.1:5678/healthz >/dev/null 2>&1 && break; sleep 3; done
sudo docker ps --filter name=n8n --format '{{.Names}} {{.Status}}'
curl -fsS http://127.0.0.1:5678/healthz && echo
