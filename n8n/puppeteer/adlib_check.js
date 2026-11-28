// Kiem ad_library_id tren Meta Ad Library web bang Puppeteer (khong dang nhap).
//
// Moi ID chay 2 buoc:
//  B1. Ton tai + thong tin:  q=<id>, search_type=keyword_unordered
//      (LUU Y: tim theo ID thi Meta BO QUA bo loc quoc gia -> buoc nay KHONG noi duoc gi ve Cam.)
//  B2. Co phan phoi o Campuchia khong: tim CUM CAU trong caption cua chinh ad,
//      search_type=keyword_exact_phrase, country=KH -> ID co nam trong ket qua khong.
//      Neu KH khong co, tim lai voi country=ALL lam doi chung:
//        ALL co + KH khong  -> o_cam = khong   (ad co that, nhung khong phan phoi o KH)
//        ALL cung khong     -> o_cam = khong_xac_dinh (cum cau khong dung de tim duoc)
//
// Du lieu lay tu JSON nhung trong HTML (ad_library_main.search_results_connection),
// cung cac truong ma SearchAPI tra ve. KHONG co like/share/view, reach, spend.
//
// Dung:  node adlib_check.js --ids 123,456
//        node adlib_check.js --ids-file ..\..\evidence\verify_registry.csv --status pending --max 10
// Tuy chon: --delay 20 (giay giua 2 request), --contrast VN (them 1 lan tim o VN),
//           --no-country (chi chay B1), --screenshot, --browser "<duong dan chrome/edge>"
// Dung ngay khi gap captcha / trang dang nhap / khong co JSON (ghi verify_status=blocked).

const fs = require('fs');
const path = require('path');
const puppeteer = require('puppeteer-core');

// ---------- tham so ----------
const argv = process.argv.slice(2);
const arg = (k, d) => { const i = argv.indexOf('--' + k); return i < 0 ? d : (argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[i + 1] : true); };
const ROOT = path.resolve(__dirname, '..', '..');
const OUT_DIR = path.join(ROOT, 'evidence', 'F_puppeteer');
const DELAY = Number(arg('delay', 20)) * 1000;
const MAX = Number(arg('max', 10));
const CONTRAST = arg('contrast', '');
const NO_COUNTRY = !!arg('no-country', false);
const SHOT = !!arg('screenshot', false);
const BROWSER = arg('browser', [
  process.env.PUPPETEER_EXECUTABLE_PATH,
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  '/usr/bin/chromium-browser', '/usr/bin/chromium',
].find(p => p && fs.existsSync(p)));

// ---------- CSV ----------
function parseCSV(text) {
  text = text.replace(/^\uFEFF/, '');
  const rows = []; let row = [], f = '', q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"') { if (text[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
    else if (c === '"') q = true;
    else if (c === ',') { row.push(f); f = ''; }
    else if (c === '\n') { row.push(f.replace(/\r$/, '')); rows.push(row); row = []; f = ''; }
    else f += c;
  }
  if (f || row.length) { row.push(f); rows.push(row); }
  const [h, ...rest] = rows;
  return rest.filter(r => r.length > 1).map(r => Object.fromEntries(h.map((k, i) => [k, r[i] ?? ''])));
}
const csvCell = v => { v = v == null ? '' : String(v); return /[",\n\r]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };

function loadIds() {
  if (arg('ids')) return String(arg('ids')).split(',').map(s => s.trim()).filter(Boolean);
  const f = arg('ids-file');
  if (!f) throw new Error('Can --ids hoac --ids-file');
  let rows = parseCSV(fs.readFileSync(path.resolve(f), 'utf8'));
  const st = arg('status');
  if (st) rows = rows.filter(r => (r.verify_status || '') === (st === 'pending' ? '' : st));
  return [...new Set(rows.map(r => r.ad_library_id).filter(Boolean))];
}

// ---------- doc JSON nhung trong HTML ----------
function extractJSONAfter(html, key) {
  let i = html.indexOf(key);
  if (i < 0) return null;
  i += key.length;
  let d = 0, j = i;
  for (; j < html.length; j++) {
    const c = html[j];
    if (c === '"') { j++; while (j < html.length && html[j] !== '"') { if (html[j] === '\\') j++; j++; } }
    else if (c === '{') d++;
    else if (c === '}') { d--; if (d === 0) break; }
  }
  try { return JSON.parse(html.slice(i, j + 1)); } catch { return null; }
}

function parseResults(html) {
  const cap = /"xfb_ad_library_is_captcha_required":(true|false)/.exec(html);
  const conn = extractJSONAfter(html, '"search_results_connection":');
  if ((cap && cap[1] === 'true') || !conn) return { blocked: true, reason: cap && cap[1] === 'true' ? 'captcha' : 'khong_co_json' };
  const ads = [];
  for (const e of conn.edges || []) for (const n of (e.node && e.node.collated_results) || []) ads.push(n);
  return { blocked: false, count: conn.count, ads, has_next: !!(conn.page_info && conn.page_info.has_next_page) };
}

const isoDate = s => (s ? new Date(s * 1000).toISOString().slice(0, 10) : '');
function adInfo(n) {
  const s = n.snapshot || {};
  const body = (s.body && s.body.text) || ((s.cards || [])[0] || {}).body || '';
  return {
    page_id: n.page_id, page_name: n.page_name, is_active: n.is_active,
    start_date: isoDate(n.start_date), end_date: isoDate(n.end_date),
    display_format: s.display_format || '', platforms: (n.publisher_platform || []).join('|'),
    collation_count: n.collation_count ?? '', cta_type: s.cta_type || '', cta_text: s.cta_text || '',
    link_url: s.link_url || ((s.cards || [])[0] || {}).link_url || '',
    page_like_count: s.page_like_count ?? '', page_profile_uri: s.page_profile_uri || '',
    page_categories: (s.page_categories || []).join('|'), caption: body,
    // cac truong Meta de null o Cam - ghi lai de thay ro la khong co
    reach_estimate: n.reach_estimate ?? 'N/A', spend: n.spend ?? 'N/A',
    targeted_or_reached_countries: (n.targeted_or_reached_countries || []).join('|') || 'N/A',
  };
}

// Cum cau de tim: dong dau co du chu, bo emoji/hashtag/link/so dien thoai, cat o khoang trang.
function pickPhrase(text) {
  const lines = String(text || '').split(/\n+/).map(l => l
    .replace(/https?:\/\/\S+|#\S+|@\S+/g, ' ')
    .replace(/[^\p{L}\p{M}\p{N}\s,.'-]/gu, ' ')
    .replace(/\d{6,}/g, ' ')
    .replace(/\s+/g, ' ').trim());
  const line = lines.find(l => (l.match(/\p{L}/gu) || []).length >= 12);
  if (!line) return '';
  if (line.length <= 45) return line;
  const cut = line.slice(0, 45);
  const sp = cut.lastIndexOf(' ');
  return sp >= 15 ? cut.slice(0, sp) : line.split(' ')[0].slice(0, 60);
}

const libUrl = (country, q, type) =>
  `https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=${country}` +
  `&media_type=all&q=${encodeURIComponent(q)}&search_type=${type}`;

const sleep = ms => new Promise(r => setTimeout(r, ms));
const jitter = () => DELAY + Math.floor(Math.random() * DELAY * 0.3);

// Lan tai dau Meta tra 1 trang 403 rat nho (dat cookie) roi JS tu tai lai trang that.
// Vi vay KHONG doc response dau, ma doi DOM co JSON (toi da ~25s).
async function load(page, url) {
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
  let html = '';
  for (let i = 0; i < 25; i++) {
    if (/\/login|checkpoint/.test(page.url())) return { blocked: true, reason: 'trang_dang_nhap' };
    try { html = await page.content(); } catch { html = ''; } // dang chuyen trang
    if (html.includes('"search_results_connection"') || /"xfb_ad_library_is_captcha_required":true/.test(html)) break;
    await sleep(1000);
  }
  return parseResults(html);
}

// ---------- chay ----------
(async () => {
  if (!BROWSER) throw new Error('Khong tim thay Chrome/Edge. Dung --browser "<duong dan>".');
  const ids = loadIds().slice(0, MAX);
  fs.mkdirSync(path.join(OUT_DIR, 'raw'), { recursive: true });
  const tag = new Date().toISOString().replace(/[-:]/g, '').slice(4, 15).replace('T', '_');
  const outFile = path.join(OUT_DIR, `adlib_check_${tag}.csv`);
  console.log(`Trinh duyet: ${BROWSER}\nSo ID: ${ids.length}, delay ~${DELAY / 1000}s\nKet qua: ${outFile}`);

  const browser = await puppeteer.launch({
    executablePath: BROWSER, headless: true,
    args: ['--lang=en-US', '--no-first-run', ...(process.platform === 'linux' ? ['--no-sandbox', '--disable-dev-shm-usage'] : [])],
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 1280, height: 1600 });
  await page.setExtraHTTPHeaders({ 'Accept-Language': 'en-US,en;q=0.9' });

  const cols = ['ad_library_id', 'verify_status', 'o_cam', 'cum_tim', 'kh_count', 'all_count',
    ...(CONTRAST ? [`co_o_${CONTRAST}`] : []),
    'page_id', 'page_name', 'is_active', 'start_date', 'end_date', 'display_format', 'platforms',
    'collation_count', 'cta_type', 'cta_text', 'link_url', 'page_like_count', 'page_profile_uri',
    'page_categories', 'reach_estimate', 'spend', 'targeted_or_reached_countries', 'caption',
    'verified_at', 'note'];
  fs.writeFileSync(outFile, '\uFEFF' + cols.join(',') + '\n');
  const write = r => fs.appendFileSync(outFile, cols.map(c => csvCell(r[c])).join(',') + '\n');

  let first = true, stop = false;
  const go = async (url) => { if (!first) await sleep(jitter()); first = false; return load(page, url); };

  for (const id of ids) {
    if (stop) break;
    const row = { ad_library_id: id, verified_at: new Date().toISOString(), o_cam: 'chua_kiem' };
    try {
      // B1: ton tai
      const r1 = await go(libUrl('ALL', id, 'keyword_unordered'));
      if (r1.blocked) { Object.assign(row, { verify_status: 'blocked', note: r1.reason }); write(row); stop = true; break; }
      const hit = r1.ads.find(a => a.ad_archive_id === id);
      fs.writeFileSync(path.join(OUT_DIR, 'raw', `${id}.json`), JSON.stringify(hit || r1.ads.slice(0, 3), null, 1));
      if (!hit) {
        Object.assign(row, { verify_status: r1.count > 0 ? 'ambiguous' : 'not_found_web',
          note: r1.count > 0 ? `tim theo ID ra ${r1.count} ad khac, khong co ID nay` : 'Ad Library khong co ID nay (count=0)' });
        write(row); console.log(id, row.verify_status); continue;
      }
      Object.assign(row, { verify_status: 'ok' }, adInfo(hit));
      if (SHOT) await page.screenshot({ path: path.join(OUT_DIR, 'raw', `${id}.png`), fullPage: false });

      // B2: co o Campuchia
      if (!NO_COUNTRY) {
        const phrase = pickPhrase(row.caption);
        row.cum_tim = phrase;
        if (!phrase) { row.o_cam = 'khong_xac_dinh'; row.note = 'caption khong du chu de tim'; }
        else {
          const rk = await go(libUrl('KH', phrase, 'keyword_exact_phrase'));
          if (rk.blocked) { row.note = 'B2 bi chan: ' + rk.reason; write(row); stop = true; break; }
          row.kh_count = rk.count;
          if (rk.ads.some(a => a.ad_archive_id === id)) row.o_cam = 'co';
          else {
            const ra = await go(libUrl('ALL', phrase, 'keyword_exact_phrase'));
            if (ra.blocked) { row.note = 'B2 bi chan: ' + ra.reason; write(row); stop = true; break; }
            row.all_count = ra.count;
            const inAll = ra.ads.some(a => a.ad_archive_id === id);
            if (inAll) row.o_cam = 'khong';
            else row.o_cam = 'khong_xac_dinh';
            if (!inAll || rk.has_next) row.note = (rk.has_next ? 'KH co nhieu trang ket qua, chi xem trang dau; ' : '') + (inAll ? '' : 'cum cau khong tim lai duoc ad');
          }
          if (CONTRAST) {
            const rc = await go(libUrl(CONTRAST, phrase, 'keyword_exact_phrase'));
            row[`co_o_${CONTRAST}`] = rc.blocked ? 'bi_chan' : (rc.ads.some(a => a.ad_archive_id === id) ? 'co' : 'khong');
          }
        }
      }
    } catch (e) {
      row.verify_status = row.verify_status || 'loi';
      row.note = String(e.message || e).slice(0, 200);
    }
    write(row);
    console.log(id, row.verify_status, 'o_cam=' + row.o_cam, row.cum_tim ? `"${row.cum_tim}"` : '');
  }
  await browser.close();
  if (stop) console.log('DUNG: Meta chan (captcha/dang nhap). Khong thu lai ngay; doi vai gio va giam toc do.');
  console.log('Xong ->', outFile);
})().catch(e => { console.error(e); process.exit(1); });
