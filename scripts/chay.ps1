# Bật n8n sau khi đã cài (CHAY.bat). Tự mở Docker Desktop nếu chưa chạy, rồi mở trình duyệt.
$ErrorActionPreference = 'Continue'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$n8nDir = Join-Path (Split-Path -Parent $PSScriptRoot) 'n8n'
$envTxt = if (Test-Path "$n8nDir\.env") { [IO.File]::ReadAllText("$n8nDir\.env") } else { '' }
$m = [regex]::Match($envTxt, '(?m)^N8N_PORT=(\d+)'); $PORT = if ($m.Success) { $m.Groups[1].Value } else { '5678' }
if (-not (Test-Path "$n8nDir\.env")) { Write-Host 'Chưa cài. Nhấp đúp CAI_DAT.bat trước.' -ForegroundColor Red; Read-Host 'Enter để đóng'; exit 1 }
docker info *> $null
if ($LASTEXITCODE -ne 0) {
  $exe = Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'
  if (Test-Path $exe) { Start-Process $exe }
  Write-Host 'Đang chờ Docker khởi động...'
  for ($i = 0; $i -lt 60; $i++) { Start-Sleep 3; docker info *> $null; if ($LASTEXITCODE -eq 0) { break } }
  if ($LASTEXITCODE -ne 0) { Write-Host 'Docker chưa chạy. Mở Docker Desktop rồi thử lại.' -ForegroundColor Red; Read-Host 'Enter để đóng'; exit 1 }
}
Push-Location $n8nDir; docker compose up -d; Pop-Location
$url = "http://localhost:$PORT"
for ($i = 0; $i -lt 60; $i++) { try { if ((Invoke-WebRequest "$url/healthz" -UseBasicParsing -TimeoutSec 3).StatusCode -eq 200) { break } } catch {}; Start-Sleep 2 }
Write-Host "n8n: $url   ·   Form chọn từ khoá: $url/form/chon-tu-khoa" -ForegroundColor Green
Start-Process $url
$dash = Join-Path $n8nDir 'output\dashboard\dashboard_moi_nhat.html'
if (Test-Path $dash) { Start-Process $dash }
