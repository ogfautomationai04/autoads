# Trien khai n8n (ban dang chay tren may nay) len 1 VM Google Compute Engine.
# Can: gcloud da cai va da dang nhap (gcloud auth login), project da bat billing, Docker Desktop dang chay tren may nay.
# Chay tu thu muc goc repo:
#   powershell -ExecutionPolicy Bypass -File deploy\gcp\trien_khai.ps1 -Project <project-id>
# Cac buoc co the chay lai: VM da co thi bo qua buoc tao.
param(
  [Parameter(Mandatory = $true)][string]$Project,
  [string]$Zone = "asia-southeast1-b",      # Singapore, gan Campuchia nhat
  [string]$Vm = "autoads-n8n",
  [string]$MachineType = "e2-medium",       # 2 vCPU, 4 GB RAM: du de build image va chay Chromium
  [string]$Repo = "https://github.com/ogfautomationai04/autoads.git"
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$tmp = Join-Path $env:TEMP "autoads_gcp"
New-Item -ItemType Directory -Force $tmp | Out-Null

Write-Host "== 1. Project, Compute API"
gcloud config set project $Project | Out-Null
gcloud services enable compute.googleapis.com

Write-Host "== 2. Tao VM (neu chua co)"
$co = gcloud compute instances list --filter="name=$Vm" --format="value(name)"
if (-not $co) {
  gcloud compute instances create $Vm --zone=$Zone --machine-type=$MachineType `
    --image-family=debian-12 --image-project=debian-cloud --boot-disk-size=30GB --boot-disk-type=pd-balanced `
    --metadata-from-file=startup-script=(Join-Path $PSScriptRoot "cai_docker.sh")
  Write-Host "Cho VM cai Docker (khoang 2 phut)..."
  Start-Sleep 120
}
$ssh = { param($cmd) gcloud compute ssh $Vm --zone=$Zone --command=$cmd; if ($LASTEXITCODE) { throw "Lenh tren VM loi: $cmd" } }

Write-Host "== 3. Lay code, build image tren VM (10-15 phut lan dau)"
& $ssh "until command -v docker >/dev/null; do sleep 5; done; if [ -d autoads ]; then git -C autoads pull -q; else git clone -q $Repo autoads; fi; sudo bash autoads/docker/build_image.sh"

Write-Host "== 4. Dong goi du lieu tren may nay (kho, tu khoa, dashboard + du lieu n8n: workflow, credential, tai khoan)"
Push-Location (Join-Path $root "n8n")
docker compose stop
$vol = (docker volume ls --format "{{.Name}}" | Where-Object { $_ -like "*n8n_data" } | Select-Object -First 1)
docker run --rm -v "${vol}:/d" -v "${tmp}:/o" alpine tar czf /o/n8n_data.tgz -C /d .
tar czf (Join-Path $tmp "output.tgz") --exclude="output/run_*.txt" output
Copy-Item .env (Join-Path $tmp "env")
docker compose up -d
Pop-Location

Write-Host "== 5. Chep len VM va khoi dong"
gcloud compute scp (Join-Path $tmp "n8n_data.tgz") (Join-Path $tmp "output.tgz") (Join-Path $tmp "env") "${Vm}:~/" --zone=$Zone
& $ssh ("cd autoads/n8n && sudo docker compose -f docker-compose.gcp.yml down 2>/dev/null; " +
  "mv ~/env .env && chmod 600 .env && sudo tar xzf ~/output.tgz && " +
  "sudo docker volume create n8n_n8n_data >/dev/null && " +
  "sudo docker run --rm -v n8n_n8n_data:/d -v ~/:/i alpine sh -c 'rm -rf /d/* && tar xzf /i/n8n_data.tgz -C /d && chown -R 1000:1000 /d' && " +
  "sudo chown -R 1000:1000 output && rm -f ~/n8n_data.tgz ~/output.tgz && " +
  "sudo docker compose -f docker-compose.gcp.yml up -d && sleep 15 && sudo docker ps --filter name=n8n --format '{{.Status}}'")
Remove-Item -Recurse -Force $tmp
Write-Host "Xong. Mo n8n: powershell -ExecutionPolicy Bypass -File deploy\gcp\mo_n8n.ps1"
