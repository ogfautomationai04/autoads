// Chup dashboard o co man hinh dien thoai (chay trong container n8n tren VM): node chup_mobile.js <url> <thu_muc_ra>
const p = require('/opt/n8n-custom-nodes/node_modules/n8n-nodes-puppeteer/node_modules/puppeteer');
const url = process.argv[2] || 'https://n8n.ogfs.asia/';
const OUT = (process.argv[3] || '/tmp/m') + '/';
require('fs').mkdirSync(OUT, { recursive: true });
(async () => {
  const b = await p.launch({ executablePath: '/usr/bin/chromium-browser', args: ['--no-sandbox'] });
  const pg = await b.newPage();
  await pg.setViewport({ width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  await pg.setUserAgent('Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148');
  await pg.goto(url, { waitUntil: 'networkidle0', timeout: 60000 });
  await new Promise((r) => setTimeout(r, 1500));
  const info = await pg.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, h: document.body.scrollHeight }));
  console.log('trang rong', info.sw, '/ man hinh', info.cw, '| cao', info.h);
  await pg.screenshot({ path: OUT + 'm1_dau_trang.png' });
  const sec = async (txt, name) => {
    const ok = await pg.evaluate((t) => { const h = [...document.querySelectorAll('h2')].find((e) => e.textContent.trim().startsWith(t)); if (!h) return false; h.scrollIntoView(); window.scrollBy(0, -110); return true; }, txt);
    if (!ok) return console.log('khong thay', txt);
    await new Promise((r) => setTimeout(r, 300));
    await pg.screenshot({ path: OUT + name });
  };
  await sec('Executive Overview', 'm2_tong_quan.png');
  await sec('Product Intelligence', 'm3_san_pham.png');
  await sec('Competitor Intelligence', 'm4_doi_thu.png');
  await sec('Key Win', 'm5_co_hoi.png');
  await sec('Dữ liệu Ads', 'm6_du_lieu.png');
  // phan tu nao tran ngang man hinh
  const tran = await pg.evaluate(() => [...document.querySelectorAll('body *')].filter((e) => { const r = e.getBoundingClientRect(); return r.right > document.documentElement.clientWidth + 2 && r.width > 0 && !e.closest('.tbl-wrap,.tabs'); })
    .slice(0, 12).map((e) => e.tagName + '.' + e.className + ' w=' + Math.round(e.getBoundingClientRect().width)));
  console.log('tran ngang:', JSON.stringify(tran));
  await b.close();
})().catch((e) => { console.error(e); process.exit(1); });
