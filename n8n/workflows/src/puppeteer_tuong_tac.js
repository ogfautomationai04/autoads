// Node Puppeteer (Run Custom Script) - tai bai gan nhat cua 1 Page bang PHIEN DANG NHAP tai khoan rieng
// (phap che duyet 26/11). Doc du lieu bai (noi dung, ngay, like, share, comment) tu JSON Facebook gui ve trang,
// KHONG bam like / comment / nhan tin. Khong ton credit.
//  - Cuon trang, moi lan cach >= 15 giay; dung khi da lui qua ngay ad chay - margin, het bai, hoac du so lan cuon.
//  - Trang dang nhap / checkpoint / captcha -> DUNG, danh dau phien_loi; cac Page sau trong luot KHONG mo nua
//    (chuyen sang ScrapeCreators).
//  - So da doi chieu 26/11: reaction_count = tong cam xuc (khop ScrapeCreators reactionCount). View: Facebook khong
//    tra so view trong dong thoi gian -> de trong.
//  - Trinh duyet: uu tien EDGE THAT tren may (ho so dang_nhap/ho_so_edge, mo bang mo_edge_debug.ps1, node noi qua
//    browserWSEndpoint) -> dung nguyen phien cua Edge, khong can file cookie. Khong co Edge -> Chromium trong Docker
//    + file bi_mat/fb_phien.json. Ca hai loi -> ScrapeCreators.
const cfg = $('Cấu hình').first().json;
const e = cfg.tuong_tac;
const st = { ...$json };
const TEN_NODE = 'Puppeteer: tải bài Page (đăng nhập)';
const DELAY = Math.max(15, Number(cfg.delay_giay) || 15) * 1000;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const EDGE = !$browser.process();   // noi vao trinh duyet co san (Edge that) thi khong co process con
const ra = (o) => [{ json: { ...st, nguon: o.phien_loi ? 'scrapecreators_du_phong' : 'puppeteer',
  pup_trinh_duyet: EDGE ? 'edge_that' : 'chromium_docker', ...o } }];

// Luot nay da gap loi phien o Page truoc -> khong mo Facebook nua.
for (let r = 0; r < $runIndex; r++) {
  let prev = [];
  try { prev = $(TEN_NODE).all(0, r); } catch (err) { prev = []; }
  if (prev.some((x) => x.json && x.json.phien_loi)) return ra({ phien_loi: true, pup_trang_thai: 'bo_qua_do_phien_loi', pup_so_request: 0 });
}

async function chay() {
// Chromium trong Docker: doc phien da luu (n8n chi duoc doc /home/node/.n8n-files; thu muc bi_mat gan :ro).
// Edge that: phien nam san trong trinh duyet -> bo qua.
let phien = {}, cookies = [];
if (!EDGE) {
try {
  const s = await helpers.createReadStream('/home/node/.n8n-files/bi_mat/fb_phien.json');
  const parts = [];
  for await (const c of s) parts.push(c);
  phien = JSON.parse(Buffer.concat(parts).toString('utf8').replace(/^﻿/, ''));
} catch (err) {
  return ra({ phien_loi: true, pup_trang_thai: 'chua_co_phien', pup_ghi_chu: String(err.message).slice(0, 120), pup_so_request: 0 });
}
cookies = (phien.cookies || []).map((c) => {
  const o = { name: c.name, value: c.value, domain: c.domain, path: c.path || '/', httpOnly: !!c.httpOnly, secure: !!c.secure };
  if (c.expires && c.expires > 0) o.expires = c.expires;
  if (c.sameSite) o.sameSite = c.sameSite;
  return o;
});
if (!cookies.length) return ra({ phien_loi: true, pup_trang_thai: 'chua_co_phien', pup_so_request: 0 });
}

// ---- doc bai tu JSON (__typename Story) ----
const BO_QUA = new Set(['attached_story', 'interesting_top_level_comments', 'comments', 'comment_rendering_instance_for_feed_location', 'top_reactions']);
function bfs(root, pred) {
  const q = [root];
  for (let i = 0; i < q.length && i < 200000; i++) {
    const x = q[i];
    if (!x || typeof x !== 'object') continue;
    if (!Array.isArray(x)) { const v = pred(x); if (v !== undefined) return v; }
    for (const k in x) if (!BO_QUA.has(k)) q.push(x[k]);
  }
  return undefined;
}
const posts = new Map();
function docStory(s) {
  const pid = String(s.post_id);
  const fb = bfs(s, (x) => (x.comet_ufi_summary_and_actions_renderer && x.comet_ufi_summary_and_actions_renderer.feedback) || undefined);
  const inFb = (pred) => (fb ? bfs(fb, pred) : undefined);
  const p = {
    id: pid,
    text: bfs(s, (x) => (x.message && typeof x.message.text === 'string' ? x.message.text : undefined)) || '',
    publishTime: bfs(s, (x) => (typeof x.creation_time === 'number' ? x.creation_time : undefined)),
    reactionCount: inFb((x) => (x.reaction_count && typeof x.reaction_count.count === 'number' ? x.reaction_count.count : undefined)),
    share_count: inFb((x) => (x.share_count && typeof x.share_count.count === 'number' ? x.share_count.count : undefined)),
    comment_count: inFb((x) => (x.comments && typeof x.comments.total_count === 'number' ? x.comments.total_count : undefined)),
    url: bfs(s, (x) => (typeof x.wwwURL === 'string' ? x.wwwURL : undefined)) || '',
  };
  const old = posts.get(pid) || {};
  const m = { ...old };
  for (const k in p) if (p[k] !== undefined && p[k] !== '' && (m[k] === undefined || m[k] === '')) m[k] = p[k];
  posts.set(pid, m);
}
function quet(o, depth) {
  if (!o || typeof o !== 'object' || depth > 400) return;
  if (o.__typename === 'Story' && o.post_id) { docStory(o); }
  for (const k in o) quet(o[k], depth + 1);
}
function docText(t) {
  for (const line of String(t).split('\n')) { if (!line) continue; try { quet(JSON.parse(line), 0); } catch (err) { /* khong phai JSON */ } }
}

// ---- mo Page ----
let soReq = 0;
const nhatKy = [];
$page.on('response', async (r) => {
  if (!r.url().includes('/api/graphql')) return;
  try { docText(await r.text()); } catch (err) { /* bo qua */ }
});
await $page.setViewport({ width: 1280, height: 900 });
if (!EDGE) {
  if (phien.user_agent) await $page.setUserAgent(phien.user_agent);
  await $page.setCookie(...cookies);
}
const url = 'https://www.facebook.com/profile.php?id=' + encodeURIComponent(st.page_id);
await $page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
soReq++; nhatKy.push({ luc: new Date().toISOString(), hanh_dong: 'mo_page', page_id: st.page_id });
await sleep(6000);
const cur = $page.url();
const coOMatKhau = !!(await $page.$('input[name="pass"]'));
if (/checkpoint|two_step_verification|captcha|\/login/i.test(cur) || coOMatKhau) {
  return ra({ phien_loi: true, pup_trang_thai: /checkpoint|two_step|captcha/i.test(cur) ? 'bi_checkpoint_dung_lai' : 'phien_het_han',
    pup_so_request: soReq, pup_nhat_ky: nhatKy });
}
const khoa = await $page.evaluate(() => /không xem được nội dung|content isn.t available|This content isn.t available/i.test(document.body.innerText.slice(0, 5000)));
if (khoa) {
  return ra({ dung: 'page_rieng_tu', tiep: false, posts: [], so_trang: 0, pup_trang_thai: 'page_bi_gioi_han',
    pup_so_request: soReq, pup_nhat_ky: nhatKy });
}
const scripts = await $page.$$eval('script[type="application/json"]', (els) => els.map((x) => x.textContent));
for (const s of scripts) docText(s);

const hanNgay = (st.min_start_ts || 0) - e.margin_ngay * 86400;
const toiDa = Number(e.puppeteer_so_lan_cuon_toi_da) || 25;
let dung = '', cuon = 0, khongMoi = 0;
for (;;) {
  const times = [...posts.values()].map((p) => Number(p.publishTime)).filter((x) => x > 0);
  const oldest = times.length ? Math.min(...times) : null;
  if (oldest && oldest < hanNgay) { dung = 'da_lui_qua_ngay_ad'; break; }
  if (cuon >= toiDa) { dung = 'du_so_trang'; break; }
  if (khongMoi >= 3) { dung = 'het_bai'; break; }   // 3 lan cuon lien khong co bai moi (tranh ket luan som khi trang tai cham)
  const truoc = posts.size;
  await sleep(DELAY + Math.floor(Math.random() * 3000));
  await $page.evaluate(() => window.scrollBy(0, 2500));
  cuon++; soReq++; nhatKy.push({ luc: new Date().toISOString(), hanh_dong: 'cuon', lan: cuon });
  await sleep(5000);
  if (/checkpoint|captcha|\/login/i.test($page.url())) {
    return ra({ phien_loi: true, pup_trang_thai: 'bi_checkpoint_dung_lai', pup_so_request: soReq, pup_nhat_ky: nhatKy });
  }
  khongMoi = posts.size > truoc ? 0 : khongMoi + 1;
}
const ds = [...posts.values()].filter((p) => p.text || p.reactionCount !== undefined).map((p) => ({
  id: p.id, url: p.url || '', text: String(p.text || '').slice(0, 4000), publishTime: p.publishTime,
  reactionCount: p.reactionCount ?? '', share_count: p.share_count ?? '', videoViewCount: '', comment_count: p.comment_count ?? '',
}));
const times = ds.map((p) => Number(p.publishTime)).filter((x) => x > 0);
// Khong doc duoc bai nao (trang chua tai / Facebook doi cau truc) -> khong ket luan "khong khop".
if (!ds.length) dung = 'loi_api: puppeteer khong doc duoc bai nao';
return ra({
  posts: ds, so_trang: cuon, dung, tiep: false, oldest_ts: times.length ? Math.min(...times) : null,
  pup_trang_thai: 'ok', pup_so_request: soReq, pup_nhat_ky: nhatKy,
});
}
try {
  return await chay();
} catch (err) {
  // Loi bat ky (timeout, Facebook doi giao dien) -> khong lam hong ca luot; ad cua Page nay = Chua ket luan.
  return ra({ posts: [], tiep: false, dung: 'loi_api: puppeteer ' + String(err.message).slice(0, 100), pup_trang_thai: 'loi' });
}
