#!/usr/bin/env bash
# Chay TREN VM: mo n8n ra ten mien (HTTPS qua Caddy) va khoa form chon tu khoa bang Basic Auth.
#   bash autoads/deploy/gcp/mo_public.sh n8n.ogfs.asia
set -euo pipefail
DOMAIN="${1:?Can ten mien, vi du n8n.ogfs.asia}"
cd "$HOME/autoads/n8n"
git -C .. pull -q
# 1. ten mien vao .env
if grep -q '^N8N_DOMAIN=' .env; then sed -i "s|^N8N_DOMAIN=.*|N8N_DOMAIN=$DOMAIN|" .env; else echo "N8N_DOMAIN=$DOMAIN" >> .env; fi
# 2. dung workflow voi link public, khong tham chieu credential (server khong giu key), import, roi tra file ve ban goc trong git
( cd workflows && N8N_PUBLIC_URL="https://$DOMAIN" N8N_KHONG_KEY=1 python3 build_workflow.py >/dev/null )
for f in demo_meta_ads_kh toi_uu_tu_khoa form_chon_tu_khoa chay_quet_nhap_key dung_lai_dashboard phan_tich_sau; do
  sudo docker exec n8n n8n import:workflow --input=/home/node/.n8n-files/workflows/$f.json 2>&1 | tail -1
done
git -C .. checkout -q -- n8n/workflows
for id in formChonTuKhoa1 chayQuetNhapKey1; do   # chayQuetNhapKey1: form chay quet, nguoi chay tu nhap key
  sudo docker exec -e N8N_CUSTOM_EXTENSIONS=/opt/n8n-custom-nodes n8n n8n publish:workflow --id=$id 2>&1 | tail -1 || true
done
# 3. bat lai n8n (bien moi) + Caddy
sudo docker compose -f docker-compose.gcp.yml up -d
for i in $(seq 1 40); do curl -fsS http://127.0.0.1:5678/healthz >/dev/null 2>&1 && break; sleep 3; done
sudo docker ps --format '{{.Names}} {{.Status}}'
