// Thử khả thi: Puppeteer mở trang Ad Library theo ID, ghi nhận có đọc được không.
// Chạy chậm (20s/trang), ít ID, không đăng nhập, gặp chặn thì ghi nhận và dừng.
import puppeteer from 'puppeteer-core';
import fs from 'fs';

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const ids = JSON.parse(fs.readFileSync('ids.json', 'utf-8'));
const outDir = '../output/probe';
fs.mkdirSync(outDir, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const browser = await puppeteer.launch({ executablePath: EDGE, headless: true, args: ['--lang=en-US'] });
const page = await browser.newPage();
await page.setViewport({ width: 1366, height: 900 });
await page.setExtraHTTPHeaders({ 'Accept-Language': 'en-US,en;q=0.9' });

const rows = [];
let blocked = false;
for (const [id, expected, name] of ids) {
  for (const country of ['ALL', 'KH']) {
    if (blocked) break;
    const url = `https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=${country}&id=${id}&media_type=all`;
    const row = { id, expected, name, country, url, ok: false };
    try {
      const resp = await page.goto(url, { waitUntil: 'networkidle2', timeout: 60000 });
      await sleep(4000);
      row.http = resp ? resp.status() : null;
      row.final_url = page.url();
      const text = await page.evaluate(() => document.body.innerText || '');
      row.text_len = text.length;
      row.snippet = text.replace(/\s+/g, ' ').slice(0, 700);
      row.login_wall = /log in|đăng nhập|checkpoint/i.test(row.final_url) || /^log in to facebook/i.test(row.snippet);
      row.captcha = /captcha|security check|confirm you.re human/i.test(text);
      row.not_in_library = /isn.t in the Ad Library|not in the Ad Library/i.test(text);
      row.has_ad_id_text = text.includes(id);
      row.has_page_name = text.includes(name);
      row.has_started_running = /Started running on/i.test(text);
      row.ok = row.has_ad_id_text && !row.not_in_library && !row.login_wall && !row.captcha;
      await page.screenshot({ path: `${outDir}/${id}_${country}.png` });
      if (row.login_wall || row.captcha) blocked = true;
    } catch (e) {
      row.error = String(e).slice(0, 200);
    }
    rows.push(row);
    console.log(JSON.stringify({ id, expected, country, ok: row.ok, not_in_library: row.not_in_library, has_id: row.has_ad_id_text, login: row.login_wall, captcha: row.captcha, len: row.text_len, err: row.error }));
    await sleep(20000);
  }
}
fs.writeFileSync(`${outDir}/probe_result.json`, JSON.stringify(rows, null, 1));
await browser.close();
console.log(blocked ? 'DUNG: bi chan (login/captcha)' : 'XONG');
