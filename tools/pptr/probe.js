// POC: mo trang chi tiet ad tren Meta Ad Library theo tung quoc gia, chup man hinh,
// va doc thong bao "Ad isn't in the Ad Library" de biet ad co phan phoi o nuoc do khong.
//
// Muc dich: giai quyet cau hoi "ad co that su chay o Campuchia khong" — thu ma API
// khong tra loi duoc (targeted_or_reached_countries rong 100%).
//
// Chay:
//   node probe.js --ids 1688780916099753,1012021931452194 --countries VN,KH --out ../evidence/F_puppeteer
//   node probe.js --from-csv ads.csv --n 5
//   node probe.js --ids X --browser chrome --headless false   (xem bang mat)
//
// LUU Y PHAP LY: day la automation trinh duyet doi voi Meta (Automated Data Collection Terms).
// Chi chay khi da co phe duyet bang van ban. Khong chia se du lieu thu duoc ra ngoai.
import puppeteer from 'puppeteer';
import fs from 'node:fs';
import path from 'node:path';

function parseArgs() {
  const a = { ids: [], countries: ['VN', 'KH'], out: '../evidence/F_puppeteer', startUrls: [],
              waitMs: 4500, browser: 'chrome', headless: true };
  const argv = process.argv.slice(2);
  for (let i = 0; i < argv.length; i++) {
    const k = argv[i];
    if (k === '--ids') a.ids = argv[++i].split(',').map(s => s.trim()).filter(Boolean);
    else if (k === '--countries') a.countries = argv[++i].split(',').map(s => s.trim().toUpperCase());
    else if (k === '--out') a.out = argv[++i];
    else if (k === '--wait') a.waitMs = Number(argv[++i]);
    else if (k === '--browser') a.browser = argv[++i];
    else if (k === '--headless') a.headless = argv[++i] !== 'false';
  }
  return a;
}

const AD_URL = (id, c) =>
  `https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=${c}&id=${id}&media_type=all`;

// Meta hien thi mot trong vai cau thong bao khi ad khong co o nuoc do
const NOT_FOUND_HINTS = [
  "isn't in the Ad Library",
  'No ads found',
  'There are no ads',
  'Không có quảng cáo',
  'không có trong Thư viện quảng cáo',
];

async function probe(browser, id, country, waitMs, shotPath) {
  const page = await browser.newPage();
  await page.setUserAgent(
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36');
  const t0 = Date.now();
  let status = 'unknown', text = '', title = '';
  try {
    const resp = await page.goto(AD_URL(id, country), { waitUntil: 'domcontentloaded', timeout: 45000 });
    await new Promise(r => setTimeout(r, waitMs));
    // doi them neu trang chua render xong
    try { await page.waitForFunction(
      () => document.body && document.body.innerText.length > 200, { timeout: 15000 }); } catch {}
    title = await page.title();
    text = await page.evaluate(() => document.body.innerText || '');
    // Modal "Link to ad" hien khi truyen id=. Cho no resolve xong:
    //   - co "Library ID: <id>"  -> ad CO o quoc gia nay
    //   - co "isn't in the Ad Library" / "No ads found" -> KHONG co
    const notFound = NOT_FOUND_HINTS.some(h => text.includes(h));
    const hasAdId = text.includes(id) &&
      (/Library ID:\s*/i.test(text) || /ID thư viện/i.test(text));
    status = notFound ? 'not_found' : (hasAdId || text.length > 800 ? 'shown' : 'empty');
    try { await page.screenshot({ path: shotPath, fullPage: false }); } catch (e2) { /* bo qua */ }
  } catch (e) {
    status = 'error';
    text = String(e && e.message || e).slice(0, 300);
  }
  const ms = Date.now() - t0;
  await page.close();
  return { id, country, status, httpStatus: null, title, ms, textLen: text.length, text, shot: shotPath };
}

async function main() {
  const a = parseArgs();
  if (!a.ids.length) { console.error('Thieu --ids'); process.exit(2); }
  const outDir = path.resolve(a.out);
  const shotDir = path.join(outDir, 'shots');
  fs.mkdirSync(shotDir, { recursive: true });

  const browser = await puppeteer.launch({
    browser: a.browser === 'chrome' ? 'chrome' : undefined,
    headless: a.headless,
    args: ['--no-sandbox', '--disable-blink-features=AutomationControlled', '--lang=en-US'],
    defaultViewport: { width: 1440, height: 1000 },
  });

  const results = [];
  for (const id of a.ids) {
    for (const c of a.countries) {
      const shot = path.join(shotDir, `${id}_${c}.png`);
      const r = await probe(browser, id, c, a.waitMs, shot);
      results.push(r);
      console.log(`[${id}] ${c} -> ${r.status} (${r.ms}ms, text=${r.textLen})`);
      // ghi text tho de kiem tra
      fs.writeFileSync(path.join(outDir, `text_${id}_${c}.txt`), r.text, 'utf8');
    }
  }
  fs.writeFileSync(path.join(outDir, 'probe_results.json'),
    JSON.stringify(results.map(({ text, ...rest }) => rest), null, 2), 'utf8');
  await browser.close();

  // tong hop
  console.log('\n=== TONG HOP ===');
  for (const id of a.ids) {
    const row = a.countries.map(c => {
      const r = results.find(x => x.id === id && x.country === c);
      return `${c}=${r ? r.status : '-'}`;
    }).join('  ');
    console.log(`  ${id}  ${row}`);
  }
}

main().catch(e => { console.error(e); process.exit(1); });
