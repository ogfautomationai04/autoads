// LUU PHIEN DANG NHAP FACEBOOK (tai khoan rieng da duoc phap che duyet) cho Puppeteer trong n8n.
//
// Cach dung (PowerShell):  cd E:\DASDSDSD\PO\n8n\dang_nhap ; node luu_phien_fb.js
//  1. Script mo mot cua so Edge RIENG (ho so trong thu muc ho_so_edge, khong dung ho so Edge cua ban).
//  2. BAN tu dang nhap tai khoan rieng (mat khau, ma 2 lop do ban go; script khong doc, khong luu mat khau).
//  3. Khi dang nhap xong, script tu luu cookie phien vao ..\bi_mat\fb_phien.json roi dong cua so.
//
// Script KHONG in gia tri cookie ra man hinh. File fb_phien.json co gia tri nhu mat khau: khong gui, khong dan vao chat.
// Muon lam moi phien: chay lai script. Thu hoi phien: Facebook > Cai dat > Bao mat va dang nhap > Noi ban da dang nhap.

const path = require('path');
const fs = require('fs');
const puppeteer = require('puppeteer-core');

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const HO_SO = path.join(__dirname, 'ho_so_edge');
const THU_MUC_RA = path.join(__dirname, '..', 'bi_mat');
const FILE_RA = path.join(THU_MUC_RA, 'fb_phien.json');
const CHO_TOI_DA_PHUT = 15;

(async () => {
  if (!fs.existsSync(EDGE)) { console.error('Khong thay Edge o ' + EDGE); process.exit(1); }
  fs.mkdirSync(THU_MUC_RA, { recursive: true });
  const browser = await puppeteer.launch({
    executablePath: EDGE, headless: false, userDataDir: HO_SO, defaultViewport: null,
    args: ['--no-first-run', '--no-default-browser-check', '--lang=vi-VN'],
  });
  const [page] = await browser.pages();
  await page.goto('https://www.facebook.com/login', { waitUntil: 'domcontentloaded' });
  const client = await page.createCDPSession();
  const layCookie = async () => (await client.send('Network.getAllCookies')).cookies
    .filter((c) => /(^|\.)facebook\.com$/.test(c.domain.replace(/^\./, '')) || c.domain.endsWith('facebook.com'));

  console.log('Hay dang nhap tai khoan RIENG trong cua so Edge vua mo (toi da ' + CHO_TOI_DA_PHUT + ' phut).');
  console.log('Neu Facebook hoi xac minh / ma 2 lop / captcha: BAN tu lam trong cua so do.');
  const het = Date.now() + CHO_TOI_DA_PHUT * 60000;
  let ok = false;
  while (Date.now() < het) {
    await new Promise((r) => setTimeout(r, 3000));
    let url = '';
    try { url = page.url(); } catch (e) { break; }
    const ck = await layCookie().catch(() => []);
    const coUser = ck.some((c) => c.name === 'c_user');
    const coXs = ck.some((c) => c.name === 'xs');
    if (coUser && coXs && !/\/(login|checkpoint|two_step_verification)/.test(url)) { ok = true; break; }
  }
  if (!ok) {
    console.error('Chua thay dang nhap thanh cong (hoac cua so da bi dong). Chua luu gi. Chay lai script khi san sang.');
    await browser.close().catch(() => {});
    process.exit(2);
  }
  await new Promise((r) => setTimeout(r, 5000));       // cho Facebook ghi xong cookie
  const ua = await browser.userAgent();
  const cookies = (await layCookie()).map((c) => ({
    name: c.name, value: c.value, domain: c.domain, path: c.path,
    expires: c.session ? -1 : c.expires, httpOnly: c.httpOnly, secure: c.secure,
    ...(c.sameSite ? { sameSite: c.sameSite } : {}),
  }));
  fs.writeFileSync(FILE_RA, JSON.stringify({ luu_luc: new Date().toISOString(), user_agent: ua, cookies }, null, 2), { mode: 0o600 });
  console.log('Da luu phien: ' + cookies.length + ' cookie (' + cookies.map((c) => c.name).join(', ') + ')');
  console.log('File: ' + FILE_RA);
  console.log('KHONG bam Dang xuat trong ho so nay: dang xuat se lam phien trong n8n het han.');
  await browser.close();
})().catch((e) => { console.error('Loi: ' + e.message); process.exit(1); });
