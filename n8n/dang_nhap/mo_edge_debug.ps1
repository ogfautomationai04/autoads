# Mo Edge (HO SO TAI KHOAN RIENG) voi cong debug 9222 de n8n/Puppeteer dung chinh trinh duyet nay.
# Chay:  powershell -ExecutionPolicy Bypass -File E:\DASDSDSD\PO\n8n\dang_nhap\mo_edge_debug.ps1
# - Chi dung ho so dang_nhap\ho_so_edge (tai khoan rieng). KHONG bat cong debug cho Edge chinh cua ban.
# - Cong chi nghe tren 127.0.0.1. Bat ky chuong trinh nao tren may cung dieu khien duoc trinh duyet nay
#   khi cong dang mo -> chay xong workflow thi dong cua so.
# - Cac co --disable-* giup Facebook van tai bai khi cua so bi thu nho / bi che.
$ErrorActionPreference = 'Stop'
$edge = Join-Path ${env:ProgramFiles(x86)} 'Microsoft\Edge\Application\msedge.exe'
if (-not (Test-Path $edge)) { $edge = Join-Path $env:ProgramFiles 'Microsoft\Edge\Application\msedge.exe' }
$hoSo = Join-Path $PSScriptRoot 'ho_so_edge'
$cong = 9222

# Neu ho so nay dang mo SAN (khong co cong debug) thi Edge se bo qua co debug -> yeu cau dong truoc.
$dangMo = Get-CimInstance Win32_Process -Filter "Name='msedge.exe'" |
  Where-Object { $_.CommandLine -and $_.CommandLine -like "*$hoSo*" }
$coCong = $false
try { Invoke-RestMethod "http://127.0.0.1:$cong/json/version" -TimeoutSec 2 | Out-Null; $coCong = $true } catch {}
if ($coCong) { Write-Host "Edge debug da mo san tren cong $cong. Khong can mo lai."; exit 0 }
if ($dangMo) { Write-Host "Ho so ho_so_edge dang mo nhung KHONG co cong debug. Dong cua so Edge do roi chay lai lenh nay."; exit 1 }

$thamSo = @(
  "--user-data-dir=`"$hoSo`"",
  "--remote-debugging-port=$cong",
  '--no-first-run', '--no-default-browser-check',
  '--disable-backgrounding-occluded-windows',
  '--disable-renderer-backgrounding',
  '--disable-background-timer-throttling',
  '--disable-features=CalculateNativeWinOcclusion',
  'https://www.facebook.com/'
)
Start-Process -FilePath $edge -ArgumentList $thamSo
for ($i = 0; $i -lt 20; $i++) {
  Start-Sleep -Milliseconds 500
  try { $v = Invoke-RestMethod "http://127.0.0.1:$cong/json/version" -TimeoutSec 2; break } catch {}
}
if (-not $v) { Write-Host "Chua thay cong $cong. Dong het cua so Edge cua ho so nay roi chay lai."; exit 1 }
Write-Host "Edge debug san sang: $($v.Browser) tren cong $cong."
Write-Host "Kiem tra cua so Edge vua mo da dang nhap Facebook tai khoan rieng. Co the thu nho cua so; KHONG dong khi workflow dang chay."
