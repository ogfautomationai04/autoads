# Trien khai n8n (ban dang chay tren may nay) len 1 VM Google Compute Engine.
# Can: gcloud da cai va da dang nhap (gcloud auth login), project da bat billing, Docker Desktop dang chay tren may nay.
# Chay tu thu muc goc repo:
#   powershell -ExecutionPolicy Bypass -File deploy\gcp\trien_khai.ps1 -Project <project-id>
# Chay lai duoc: VM da co thi bo qua buoc tao; -BoQuaBuild de khong build lai image.
param(
  [Parameter(Mandatory = $true)][string]$Project,
  [string]$Zone = "asia-southeast1-b",      # Singapore, gan Campuchia nhat
  [string]$Vm = "autoads-n8n",
  [string]$MachineType = "e2-medium",       # 2 vCPU, 4 GB RAM: du de build image va chay Chromium
  [string]$Repo = "https://github.com/ogfautomationai04/autoads.git",
  [switch]$BoQuaBuild
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$tmp = Join-Path $env:TEMP "autoads_gcp"
New-Item -ItemType Directory -Force $tmp | Out-Null
function Chay-TrenVm($cmd) {
  gcloud compute ssh $Vm --zone=$Zone --quiet --strict-host-key-checking=no --command=$cmd
  if ($LASTEXITCODE) { throw "Lenh tren VM loi: $cmd" }
}

Write-Host "== 1. Project, Compute API"
gcloud config set project $Project --quiet | Out-Null
gcloud services enable compute.googleapis.com
if ($LASTEXITCODE) { throw "Khong bat duoc Compute API" }

Write-Host "== 2. Tao VM (neu chua co)"
$co = gcloud compute instances list --filter="name=$Vm" --format="value(name)"
if (-not $co) {
  $startup = Join-Path $PSScriptRoot "cai_docker.sh"
  gcloud compute instances create $Vm --zone=$Zone --machine-type=$MachineType `
    --image-family=debian-12 --image-project=debian-cloud --boot-disk-size=30GB --boot-disk-type=pd-balanced `
    "--metadata-from-file=startup-script=$startup"
  if ($LASTEXITCODE) { throw "Khong tao duoc VM" }
  Write-Host "Cho VM khoi dong..."
  Start-Sleep 60
}

Write-Host "== 3. Lay code, build image tren VM (10-15 phut lan dau)"
$build = if ($BoQuaBuild) { "true" } else { "sudo bash autoads/docker/build_image.sh" }
Chay-TrenVm "for i in `$(seq 1 60); do command -v docker >/dev/null && break; sleep 5; done; if [ -d autoads ]; then git -C autoads pull -q; else git clone -q $Repo autoads; fi; $build"

Write-Host "== 4. Dong goi du lieu tren may nay (kho, tu khoa, dashboard + du lieu n8n: workflow, credential, tai khoan)"
Push-Location (Join-Path $root "n8n")
docker compose stop
$vol = (docker volume ls --format "{{.Name}}" | Where-Object { $_ -like "*n8n_data" } | Select-Object -First 1)
docker run --rm --user root --entrypoint tar -v "${vol}:/d" -v "${tmp}:/o" n8n-nodes-puppeteer czf /o/n8n_data.tgz -C /d .
if ($LASTEXITCODE) { Pop-Location; throw "Khong dong goi duoc volume $vol" }
tar czf (Join-Path $tmp "output.tgz") --exclude="output/run_*.txt" output
Copy-Item .env (Join-Path $tmp "env")
Pop-Location

Write-Host "== 5. Chep len VM va khoi dong"
gcloud compute scp (Join-Path $tmp "n8n_data.tgz") (Join-Path $tmp "output.tgz") (Join-Path $tmp "env") "${Vm}:/tmp/" --zone=$Zone --quiet --strict-host-key-checking=no
if ($LASTEXITCODE) { throw "Khong chep duoc du lieu len VM" }
Chay-TrenVm "bash autoads/deploy/gcp/khoi_phuc.sh"
Remove-Item -Recurse -Force $tmp
Write-Host "Xong. Mo n8n: powershell -ExecutionPolicy Bypass -File deploy\gcp\mo_n8n.ps1"
