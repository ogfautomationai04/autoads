// Chup anh giao dien cho README tu ban public (chay trong container n8n tren VM):
//   node chup_giao_dien.js https://n8n.ogfs.asia /tmp/anh
const p = require('/opt/n8n-custom-nodes/node_modules/n8n-nodes-puppeteer/node_modules/puppeteer');
const BASE = (process.argv[2] || 'https://n8n.ogfs.asia').replace(/\/+$/, '');
const OUT = (process.argv[3] || '/tmp/anh') + '/';
require('fs').mkdirSync(OUT, { recursive: true });
const cho = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  const b = await p.launch({ executablePath: '/usr/bin/chromium-browser', args: ['--no-sandbox'] });
  // 1. Desktop: dau dashboard (header co nut Chay quet / Chon tu khoa / n8n)
  let pg = await b.newPage();
  await pg.setViewport({ width: 1440, height: 900 });
  await pg.goto(BASE + '/', { waitUntil: 'networkidle0', timeout: 60000 });
  await cho(1500);
  await pg.screenshot({ path: OUT + '01_tong_quan.png' });
  await pg.close();
  // 2. Form chay quet (nhap key) va form chon tu khoa
  pg = await b.newPage();
  await pg.setViewport({ width: 1100, height: 900 });
  await pg.goto(BASE + '/form/chay-quet', { waitUntil: 'networkidle0', timeout: 60000 });
  await cho(1000);
  await pg.screenshot({ path: OUT + '12_form_chay_quet.png', fullPage: true });
  await pg.goto(BASE + '/form/chon-tu-khoa', { waitUntil: 'networkidle0', timeout: 60000 });
  await cho(1000);
  await pg.screenshot({ path: OUT + '05_form_chon_tu_khoa.png', fullPage: true });
  await pg.close();
  // 3. Mobile 390px: dau trang, ngăn loc nganh mo, bang cuon ngang
  pg = await b.newPage();
  await pg.setViewport({ width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  await pg.setUserAgent('Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148');
  await pg.goto(BASE + '/', { waitUntil: 'networkidle0', timeout: 60000 });
  await cho(1500);
  await pg.screenshot({ path: OUT + '13_mobile_dau_trang.png' });
  await pg.click('#mo-nganh');
  await cho(500);
  await pg.screenshot({ path: OUT + '14_mobile_loc_nganh.png' });
  await pg.click('#mo-nganh');
  await cho(300);
  const ok = await pg.evaluate(() => {
    const h = [...document.querySelectorAll('h2')].find((e) => e.textContent.trim().startsWith('Product Intelligence'));
    if (!h) return false; h.scrollIntoView(); window.scrollBy(0, -10); return true;
  });
  if (!ok) console.log('khong thay Product Intelligence');
  await cho(400);
  await pg.screenshot({ path: OUT + '15_mobile_bang.png' });
  await b.close();
  console.log(require('fs').readdirSync(OUT).join(' '));
})().catch((e) => { console.error(e); process.exit(1); });
