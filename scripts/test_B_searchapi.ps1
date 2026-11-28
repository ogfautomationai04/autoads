# Test phuong an B (SearchAPI.io - Meta Ad Library) cho Campuchia. Chi doc du lieu, khong ghi vao he thong nao khac.
# Chay:  powershell -ExecutionPolicy Bypass -File E:\DASDSDSD\PO\scripts\test_B_searchapi.ps1
# API key duoc hoi luc chay (an), gui qua header Authorization, KHONG luu vao file/log.
param(
  [int]$MaxPages    = 2,      # so trang ket qua toi da / tu khoa
  [int]$MaxRequests = 60,     # tran so request (tranh ton credit)
  [string]$Country  = "KH",
  [int]$SampleSize  = 30      # so ban ghi xuat ra de doi chieu thu cong
)
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$proj   = Split-Path -Parent $PSScriptRoot
$outDir = Join-Path $proj "evidence\B_searchapi"
$rawDir = Join-Path $outDir "raw"
New-Item -ItemType Directory -Force -Path $rawDir | Out-Null

$sec = Read-Host "Dan SearchAPI API key (chi nhap tai day, khong gui vao chat)" -AsSecureString
$key = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec))
$headers = @{ Authorization = "Bearer $key" }
$base = "https://www.searchapi.io/api/v1/search"
$script:reqCount = 0
$log = New-Object System.Collections.ArrayList
$utf8 = New-Object Text.UTF8Encoding($false)

function Build-Query($h) {
  ($h.GetEnumerator() | ForEach-Object { "{0}={1}" -f [Uri]::EscapeDataString($_.Key), [Uri]::EscapeDataString([string]$_.Value) }) -join "&"
}

function Invoke-Search($params, $tag) {
  if ($script:reqCount -ge $MaxRequests) { throw "Dat tran MaxRequests=$MaxRequests, dung de tiet kiem credit." }
  $script:reqCount++
  $n = $script:reqCount
  $sw = [Diagnostics.Stopwatch]::StartNew()
  $status = "OK"; $resp = $null; $err = ""; $text = $null
  try {
    $url = $base + "?" + (Build-Query $params)
    $wr = Invoke-WebRequest -Uri $url -Headers $headers -UseBasicParsing -TimeoutSec 90
    $text = $utf8.GetString($wr.RawContentStream.ToArray())
    $resp = $text | ConvertFrom-Json
  } catch {
    $status = "ERROR"
    $err = $_.Exception.Message
    if ($_.ErrorDetails -and $_.ErrorDetails.Message) { $err += " | " + $_.ErrorDetails.Message }
    elseif ($_.Exception.Response) {
      try { $sr = New-Object IO.StreamReader($_.Exception.Response.GetResponseStream()); $err += " | " + $sr.ReadToEnd() } catch {}
    }
  }
  $sw.Stop()
  [void]$log.Add([pscustomobject]@{ request = $n; tag = $tag; status = $status; ms = $sw.ElapsedMilliseconds; error = $err })
  if ($text) { [IO.File]::WriteAllText((Join-Path $rawDir ("{0:000}_{1}.json" -f $n, $tag)), $text, $utf8) }
  Write-Host ("[{0:000}] {1} -> {2} ({3} ms) {4}" -f $n, $tag, $status, $sw.ElapsedMilliseconds, $err)
  Start-Sleep -Milliseconds 800
  return $resp
}

function NA($v) { if ($null -eq $v -or "$v".Trim() -eq "") { "N/A" } else { "$v" } }
function To-Date($v) {
  if ($null -eq $v -or "$v" -eq "") { return "N/A" }
  $s = "$v"
  if ($s -match '^\d{9,11}$') { return ([DateTimeOffset]::FromUnixTimeSeconds([long]$s)).UtcDateTime.ToString("yyyy-MM-dd") }
  return $s
}

function Convert-Ad($ad, $kw, $src) {
  $snap = $ad.snapshot
  $body = $null
  if ($snap -and $snap.body -and $snap.body.text) { $body = $snap.body.text }
  elseif ($snap -and $snap.cards -and @($snap.cards).Count -gt 0) { $body = @($snap.cards)[0].body }
  $imgs = @(); if ($snap -and $snap.images) { $imgs = @($snap.images) }
  $vids = @(); if ($snap -and $snap.videos) { $vids = @($snap.videos) }
  $cards = @(); if ($snap -and $snap.cards) { $cards = @($snap.cards) }
  $media = "N/A"
  if ($vids.Count -gt 0) { $media = "video" } elseif ($imgs.Count -gt 0) { $media = "image" } elseif ($cards.Count -gt 0) { $media = "carousel" }
  $imgUrl = $null
  if ($imgs.Count -gt 0) { $imgUrl = $imgs[0].original_image_url }
  elseif ($cards.Count -gt 0) { $imgUrl = $cards[0].original_image_url }
  $vidUrl = $null
  if ($vids.Count -gt 0) { $vidUrl = $vids[0].video_hd_url; if (-not $vidUrl) { $vidUrl = $vids[0].video_sd_url } }
  $link = $null; if ($snap) { $link = $snap.link_url }
  if (-not $link -and $cards.Count -gt 0) { $link = $cards[0].link_url }
  $plat = $null; if ($ad.publisher_platform) { $plat = (@($ad.publisher_platform) -join ",") }
  $id = $ad.ad_archive_id
  [pscustomobject][ordered]@{
    ad_library_id = NA $id
    ad_url        = if ($id) { "https://www.facebook.com/ads/library/?id=$id" } else { "N/A" }
    page_id       = NA $ad.page_id
    page_name     = NA $ad.page_name
    body_text     = NA $body
    media_type    = $media
    image_url     = NA $imgUrl
    video_url     = NA $vidUrl
    start_date    = To-Date $ad.start_date
    end_date      = To-Date $ad.end_date
    is_active     = NA $ad.is_active
    platforms     = NA $plat
    cta_type      = if ($snap) { NA $snap.cta_type } else { "N/A" }
    cta_text      = if ($snap) { NA $snap.cta_text } else { "N/A" }
    link_url      = NA $link
    keyword       = $kw
    source        = $src
    collected_at  = (Get-Date).ToUniversalTime().ToString("yyyy-MM-dd HH:mm:ss")
  }
}

# ---------- Doc tu khoa ----------
$kwFile = Join-Path $PSScriptRoot "keywords.csv"
$keywords = @(Import-Csv -Path $kwFile -Encoding UTF8 | Where-Object { $_.active -eq "1" })
if ($keywords.Count -eq 0) { throw "keywords.csv khong co tu khoa active=1" }

$all = New-Object System.Collections.ArrayList
$kwStats = New-Object System.Collections.ArrayList
$t0 = Get-Date

# ---------- B1 + B2: tim theo tu khoa ----------
$i = 0
foreach ($k in $keywords) {
  $i++
  $tag = "kw{0:00}" -f $i
  $p = [ordered]@{ engine = "meta_ad_library"; q = $k.keyword; country = $Country; active_status = "active"; ad_type = "all" }
  $total = "N/A"; $fetched = 0; $pagesDone = 0; $status = "OK"
  for ($pg = 1; $pg -le $MaxPages; $pg++) {
    $r = Invoke-Search $p ("{0}_p{1}" -f $tag, $pg)
    if (-not $r) { $status = "ERROR"; break }
    $pagesDone++
    if ($pg -eq 1 -and $r.search_information) { $total = $r.search_information.total_results }
    foreach ($ad in @($r.ads)) { if ($ad) { [void]$all.Add((Convert-Ad $ad $k.keyword "searchapi")); $fetched++ } }
    $next = $null; if ($r.pagination) { $next = $r.pagination.next_page_token }
    if (-not $next) { break }
    $p["next_page_token"] = $next
  }
  [void]$kwStats.Add([pscustomobject]@{ keyword = $k.keyword; lang = $k.lang; total_results_reported = $total; ads_fetched = $fetched; pages_fetched = $pagesDone; status = $status })
  if ($i -eq 1 -and $status -eq "ERROR") {
    Write-Host "`nB1 THAT BAI ngay request dau. Xem loi o tren (country=$Country co duoc ho tro khong? key dung chua?). Dung de khong ton credit." -ForegroundColor Red
    $log | Export-Csv (Join-Path $outDir "requests_log.csv") -NoTypeInformation -Encoding UTF8
    return
  }
}

# ---------- B3: theo Page (tuy chon, doc scripts\pages.csv) ----------
$pagesFile = Join-Path $PSScriptRoot "pages.csv"
$pageRows = @(); if (Test-Path $pagesFile) { $pageRows = @(Import-Csv -Path $pagesFile -Encoding UTF8 | Where-Object { $_.page_name }) }
$cand = New-Object System.Collections.ArrayList
$j = 0
foreach ($pr in $pageRows) {
  $j++
  $r = Invoke-Search ([ordered]@{ engine = "meta_ad_library_page_search"; q = $pr.page_name; country = $Country }) ("pg{0:00}_search" -f $j)
  if (-not $r) { continue }
  $top = @($r.page_results) | Select-Object -First 3
  $rank = 0
  foreach ($c in $top) { $rank++; [void]$cand.Add([pscustomobject]@{ query = $pr.page_name; rank = $rank; page_id = $c.page_id; name = $c.name; category = $c.category; likes = $c.likes; verified = $c.verification }) }
  if ($top.Count -gt 0) {
    $pid1 = @($top)[0].page_id
    $r2 = Invoke-Search ([ordered]@{ engine = "meta_ad_library"; page_id = $pid1; country = $Country; active_status = "active"; ad_type = "all" }) ("pg{0:00}_ads" -f $j)
    if ($r2) { foreach ($ad in @($r2.ads)) { if ($ad) { [void]$all.Add((Convert-Ad $ad ("PAGE:" + $pr.page_name) "searchapi")) } } }
  }
}
if ($cand.Count -gt 0) { $cand | Export-Csv (Join-Path $outDir "pages_candidates.csv") -NoTypeInformation -Encoding UTF8 }

# ---------- Gop, loai trung theo ID ----------
$byId = @{}
$dupCount = 0
foreach ($a in $all) {
  if ($a.ad_library_id -eq "N/A") { continue }
  if ($byId.ContainsKey($a.ad_library_id)) {
    $dupCount++
    $old = $byId[$a.ad_library_id]
    if ($old.keyword -notlike "*$($a.keyword)*") { $old.keyword = $old.keyword + " | " + $a.keyword }
  } else { $byId[$a.ad_library_id] = $a }
}
$unique = @($byId.Values)
$unique | Export-Csv (Join-Path $outDir "ads_B_searchapi.csv") -NoTypeInformation -Encoding UTF8
$kwStats | Export-Csv (Join-Path $outDir "keyword_stats.csv") -NoTypeInformation -Encoding UTF8
$log | Export-Csv (Join-Path $outDir "requests_log.csv") -NoTypeInformation -Encoding UTF8

# ---------- Mau 30 ban ghi de doi chieu thu cong voi web (B4) ----------
$n = [Math]::Min($SampleSize, $unique.Count)
$unique | Get-Random -Count $n | ForEach-Object {
  [pscustomobject][ordered]@{
    ad_url = $_.ad_url; ad_library_id = $_.ad_library_id; page_name = $_.page_name; start_date = $_.start_date
    caption_80 = if ($_.body_text.Length -gt 80) { $_.body_text.Substring(0, 80) } else { $_.body_text }
    web_id_ok = ""; web_page_ok = ""; web_start_date_ok = ""; web_caption_ok = ""; web_still_active = ""; media_link_opens = ""; ghi_chu = ""
  }
} | Export-Csv (Join-Path $outDir "verify_sample.csv") -NoTypeInformation -Encoding UTF8

# ---------- Tom tat ----------
$fields = "ad_library_id","page_id","page_name","body_text","media_type","image_url","video_url","start_date","end_date","platforms","cta_type","cta_text","link_url"
$lines = New-Object System.Collections.ArrayList
[void]$lines.Add("=== TOM TAT TEST B (SearchAPI.io) - " + (Get-Date -Format "yyyy-MM-dd HH:mm") + " ===")
[void]$lines.Add("Country=$Country | tu khoa chay: $($keywords.Count) | so request: $script:reqCount | loi: $(@($log | Where-Object status -eq 'ERROR').Count)")
[void]$lines.Add("Ban ghi tho: $($all.Count) | duy nhat theo ID: $($unique.Count) | trung bi loai: $dupCount")
[void]$lines.Add("Thoi gian chay: " + [int]((Get-Date) - $t0).TotalSeconds + " giay")
[void]$lines.Add("")
[void]$lines.Add("Do day du truong (% ban ghi co du lieu, khong tinh N/A):")
foreach ($f in $fields) {
  $have = @($unique | Where-Object { $_.$f -ne "N/A" }).Count
  $pct = if ($unique.Count -gt 0) { [Math]::Round(100.0 * $have / $unique.Count, 1) } else { 0 }
  [void]$lines.Add(("  {0,-14} {1,5}%  ({2}/{3})" -f $f, $pct, $have, $unique.Count))
}
[void]$lines.Add("")
[void]$lines.Add("Theo tu khoa (tong bao cao / da lay):")
foreach ($s in $kwStats) { [void]$lines.Add(("  [{0}] {1,-32} total={2}  fetched={3}  pages={4}  {5}" -f $s.lang, $s.keyword, $s.total_results_reported, $s.ads_fetched, $s.pages_fetched, $s.status)) }
$lines | Out-File (Join-Path $outDir "summary.txt") -Encoding utf8
$lines | ForEach-Object { Write-Host $_ }
Write-Host "`nXong. File ket qua o: $outDir" -ForegroundColor Green
