# Thu 8 tu khoa moi tren Meta Ad Library (SearchAPI), 1 trang moi tu khoa, country KH.
# Chi doc du lieu, ghi vao thu muc nay. API key duoc hoi luc chay, KHONG luu vao file.
# Chay: powershell -ExecutionPolicy Bypass -File E:\DASDSDSD\PO\toi_uu_keyword\thu_8\thu_8_tu_khoa.ps1
param(
  [int]$MaxPages = 1,
  [string]$Country = "KH"
)
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$dir = $PSScriptRoot
$rawDir = Join-Path $dir "raw"
New-Item -ItemType Directory -Force -Path $rawDir | Out-Null
$utf8 = New-Object Text.UTF8Encoding($false)

$sec = Read-Host "Dan SearchAPI API key (chi nhap tai day)" -AsSecureString
$key = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec))
$headers = @{ Authorization = "Bearer $key" }
$base = "https://www.searchapi.io/api/v1/search"

function Build-Query($h) {
  ($h.GetEnumerator() | ForEach-Object { "{0}={1}" -f [Uri]::EscapeDataString($_.Key), [Uri]::EscapeDataString([string]$_.Value) }) -join "&"
}

function Invoke-Search($params, $tag) {
  $url = $base + "?" + (Build-Query $params)
  try {
    $wr = Invoke-WebRequest -Uri $url -Headers $headers -UseBasicParsing -TimeoutSec 90
    $text = $utf8.GetString($wr.RawContentStream.ToArray())
    [IO.File]::WriteAllText((Join-Path $rawDir ($tag + ".json")), $text, $utf8)
    Write-Host ("{0} -> OK" -f $tag)
    Start-Sleep -Milliseconds 800
    return ($text | ConvertFrom-Json)
  } catch {
    Write-Host ("{0} -> LOI: {1}" -f $tag, $_.Exception.Message) -ForegroundColor Red
    Start-Sleep -Milliseconds 800
    return $null
  }
}

$kws = @(Import-Csv -Path (Join-Path $dir "tu_khoa_thu.csv") -Encoding UTF8)
$summary = New-Object System.Collections.ArrayList
$sample = New-Object System.Collections.ArrayList
$i = 0
foreach ($k in $kws) {
  $i++
  $tag = "kw{0:00}_{1}" -f $i, $k.nhom
  $p = [ordered]@{ engine = "meta_ad_library"; q = $k.keyword; country = $Country; active_status = "active"; ad_type = "all" }
  $total = "N/A"; $fetched = 0; $khmer = 0; $status = "OK"
  for ($pg = 1; $pg -le $MaxPages; $pg++) {
    $r = Invoke-Search $p ("{0}_p{1}" -f $tag, $pg)
    if (-not $r) { $status = "LOI"; break }
    if ($pg -eq 1 -and $r.search_information) { $total = $r.search_information.total_results }
    foreach ($ad in @($r.ads)) {
      if (-not $ad) { continue }
      $fetched++
      $body = ""
      if ($ad.snapshot -and $ad.snapshot.body -and $ad.snapshot.body.text) { $body = [string]$ad.snapshot.body.text }
      $isKh = $body -match '[\u1780-\u17FF]'
      if ($isKh) { $khmer++ }
      $flat = ($body -replace '\s+', ' ').Trim()
      $cat = $flat.Substring(0, [Math]::Min(200, $flat.Length))
      [void]$sample.Add([pscustomobject]@{
        nhom = $k.nhom; keyword = $k.keyword; ad_library_id = [string]$ad.ad_library_id
        page_name = [string]$ad.page_name; start_date = [string]$ad.start_date
        co_chu_khmer = $isKh; noi_dung_200 = $cat })
    }
    $next = $null; if ($r.pagination) { $next = $r.pagination.next_page_token }
    if (-not $next) { break }
    $p["next_page_token"] = $next
  }
  [void]$summary.Add([pscustomobject]@{ nhom = $k.nhom; keyword = $k.keyword; total_results = $total;
    ads_lay_ve = $fetched; ads_co_chu_khmer = $khmer; trang_thai = $status })
}

$summary | Export-Csv (Join-Path $dir "ket_qua_tom_tat.csv") -NoTypeInformation -Encoding UTF8
$sample | Export-Csv (Join-Path $dir "mau_ad.csv") -NoTypeInformation -Encoding UTF8
Write-Host "Xong. Xem ket_qua_tom_tat.csv va mau_ad.csv trong $dir"
