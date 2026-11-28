// Node Puppeteer (Run Custom Script) - kiem 1 ad tren Meta Ad Library web, KHONG dang nhap.
// Port tu n8n/puppeteer/adlib_check.js (da kiem 10/10 ID ngay 20/11).
//  B1. Ton tai: tim q=<id> (Meta bo qua bo loc quoc gia khi tim theo ID).
//  B2. Co phan phoi o Campuchia: tim CUM CAU trong caption, keyword_exact_phrase, country=KH.
//      Khong thay o KH -> tim lai country=ALL de phan biet "khong o KH" va "khong xac dinh".
// Gioi han da duyet: tuan tu, >= 15 giay giua 2 request, dung ngay khi gap captcha / trang dang nhap.
const cfg = $('Cấu hình').first().json;
const DELAY = Math.max(15, Number(cfg.delay_giay) || 15) * 1000;
const id = String($json.ad_library_id || '');
// Khong co ad moi trong luot nay -> khong gui request nao.
if (!id) return [{ ...$json, verify_status: 'khong_co_ad_moi', blocked: false, nhat_ky_request: [] }];
// Da bi chan o ad truoc trong luot nay -> KHONG gui them request nao (quy dinh: dung ngay khi bi chan).
for (let r = 0; r < $runIndex; r++) {
  let prev = [];
  try { prev = $('Bị Meta chặn?').all(0, r); } catch (e) { prev = []; }
  if (prev.length) return [{ ...$json, verify_status: 'bo_qua_do_bi_chan', o_cam: 'chua_kiem', blocked: false,
    ghi_chu_kiem: 'bo qua: luot nay da bi Meta chan o ad truoc', nhat_ky_request: [], kiem_luc: new Date().toISOString() }];
}
const log = [];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const jitter = () => DELAY + Math.floor(Math.random() * DELAY * 0.3);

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
  try { return JSON.parse(html.slice(i, j + 1)); } catch (e) { return null; }
}

function parseResults(html) {
  const cap = /"xfb_ad_library_is_captcha_required":(true|false)/.exec(html);
  const conn = extractJSONAfter(html, '"search_results_connection":');
  if ((cap && cap[1] === 'true') || !conn) return { blocked: true, reason: cap && cap[1] === 'true' ? 'captcha' : 'khong_co_json' };
  const ads = [];
  for (const e of conn.edges || []) for (const n of (e.node && e.node.collated_results) || []) ads.push(n);
  return { blocked: false, count: conn.count, ads, has_next: !!(conn.page_info && conn.page_info.has_next_page) };
}

function pickPhrase(text) {
  const lines = String(text || '').split(/\n+/).map((l) => l
    .replace(/https?:\/\/\S+|#\S+|@\S+/g, ' ')
    .replace(/[^\p{L}\p{M}\p{N}\s,.'-]/gu, ' ')
    .replace(/\d{6,}/g, ' ')
    .replace(/\s+/g, ' ').trim());
  const line = lines.find((l) => (l.match(/\p{L}/gu) || []).length >= 12);
  if (!line) return '';
  if (line.length <= 45) return line;
  const cut = line.slice(0, 45);
  const sp = cut.lastIndexOf(' ');
  return sp >= 15 ? cut.slice(0, sp) : line.split(' ')[0].slice(0, 60);
}

const libUrl = (country, q, type) =>
  'https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=' + country +
  '&media_type=all&q=' + encodeURIComponent(q) + '&search_type=' + type;

// Lan tai dau Meta tra 1 trang 403 nho (dat cookie) roi tu tai lai -> doi DOM co JSON (toi da ~25s).
let first = true;
async function load(url, buoc) {
  if (!first) await sleep(jitter());
  first = false;
  const t0 = Date.now();
  await $page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
  let html = '', r;
  for (let i = 0; i < 25; i++) {
    if (/\/login|checkpoint/.test($page.url())) { r = { blocked: true, reason: 'trang_dang_nhap' }; break; }
    try { html = await $page.content(); } catch (e) { html = ''; }
    if (html.includes('"search_results_connection"') || /"xfb_ad_library_is_captcha_required":true/.test(html)) break;
    await sleep(1000);
  }
  r = r || parseResults(html);
  log.push({ ad_library_id: id, buoc, url, thoi_diem: new Date(t0).toISOString(), ms: Date.now() - t0,
    ket_qua: r.blocked ? 'bi_chan:' + r.reason : 'count=' + r.count });
  return r;
}

const out = { ...$json, verify_status: '', o_cam: 'chua_kiem', cum_tim: '', blocked: false, ghi_chu_kiem: '' };
await $page.setExtraHTTPHeaders({ 'Accept-Language': 'en-US,en;q=0.9' });
await $page.setViewport({ width: 1280, height: 1600 });

try {
  // B1: ID con ton tai tren Ad Library?
  const r1 = await load(libUrl('ALL', id, 'keyword_unordered'), 'B1_ton_tai');
  if (r1.blocked) {
    Object.assign(out, { verify_status: 'blocked', blocked: true, ghi_chu_kiem: r1.reason });
  } else {
    const hit = r1.ads.find((a) => a.ad_archive_id === id);
    if (!hit) {
      out.verify_status = r1.count > 0 ? 'ambiguous' : 'not_found_web';
      out.ghi_chu_kiem = r1.count > 0 ? 'tim theo ID ra ad khac' : 'Ad Library khong co ID nay';
    } else {
      out.verify_status = 'ok';
      out.dang_chay = hit.is_active;
      // B2: co phan phoi o Campuchia?
      const phrase = pickPhrase(out.body_text);
      out.cum_tim = phrase;
      if (!phrase) { out.o_cam = 'khong_xac_dinh'; out.ghi_chu_kiem = 'caption khong du chu de tim'; }
      else {
        const rk = await load(libUrl('KH', phrase, 'keyword_exact_phrase'), 'B2_KH');
        if (rk.blocked) Object.assign(out, { blocked: true, ghi_chu_kiem: 'B2 bi chan: ' + rk.reason });
        else if (rk.ads.some((a) => a.ad_archive_id === id)) out.o_cam = 'co';
        else {
          const ra = await load(libUrl('ALL', phrase, 'keyword_exact_phrase'), 'B2_ALL_doi_chung');
          if (ra.blocked) Object.assign(out, { blocked: true, ghi_chu_kiem: 'B2 bi chan: ' + ra.reason });
          else {
            out.o_cam = ra.ads.some((a) => a.ad_archive_id === id) ? 'khong' : 'khong_xac_dinh';
            if (out.o_cam === 'khong_xac_dinh') out.ghi_chu_kiem = 'cum cau khong tim lai duoc ad';
          }
        }
      }
    }
  }
} catch (e) {
  out.verify_status = out.verify_status || 'loi';
  out.ghi_chu_kiem = String((e && e.message) || e).slice(0, 200);
}
out.nhat_ky_request = log;
out.kiem_luc = new Date().toISOString();
return [out];
