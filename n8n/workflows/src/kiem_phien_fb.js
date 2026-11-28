// Kiem tra phien dang nhap Facebook trong Puppeteer (khong tuong tac, khong doc du lieu ca nhan).
// Dau vao: file nhi phan tu node "Đọc phiên đã lưu" (bi_mat/fb_phien.json). Doc ngay trong node nay de cookie
// khong di qua node nao khac. Dau ra: CHI trang thai, khong tra cookie.
const EDGE = !$browser.process();   // noi vao Edge that tren may -> dung phien san co cua Edge
let phien = {};
if (!EDGE) try {
  const b = typeof $binary !== 'undefined' && $binary && $binary.data;   // $input bi node Puppeteer ghi de
  let txt = '';
  if (b && b.id && helpers && helpers.getBinaryDataBuffer) txt = (await helpers.getBinaryDataBuffer(0, 'data')).toString('utf8');
  else if (b && b.data) txt = Buffer.from(b.data, 'base64').toString('utf8');
  phien = txt ? JSON.parse(txt.replace(/^﻿/, '')) : {};
} catch (e) {
  return [{ json: { trang_thai: 'loi_doc_file_phien', ghi_chu: String(e.message).slice(0, 200) } }];
}
const cookies = (phien.cookies || []).map((c) => {
  const o = { name: c.name, value: c.value, domain: c.domain, path: c.path || '/', httpOnly: !!c.httpOnly, secure: !!c.secure };
  if (c.expires && c.expires > 0) o.expires = c.expires;
  if (c.sameSite) o.sameSite = c.sameSite;
  return o;
});
if (!EDGE && !cookies.length) return [{ json: { trang_thai: 'chua_co_phien', ghi_chu: 'Chua co file fb_phien.json: chay dang_nhap/luu_phien_fb.js truoc.' } }];
if (!EDGE) {
  if (phien.user_agent) await $page.setUserAgent(phien.user_agent);
  await $page.setCookie(...cookies);
}
await $page.goto('https://www.facebook.com/', { waitUntil: 'domcontentloaded', timeout: 60000 });
await new Promise((r) => setTimeout(r, 4000));
const url = $page.url();
const coOMatKhau = !!(await $page.$('input[name="pass"]'));
const conCookie = (await $page.cookies()).some((c) => c.name === 'c_user');
let trang_thai = 'da_dang_nhap';
if (/checkpoint|two_step_verification|captcha/i.test(url)) trang_thai = 'bi_checkpoint_dung_lai';
else if (/\/login/.test(url) || coOMatKhau || !conCookie) trang_thai = 'phien_het_han';
return [{ json: {
  trang_thai,
  trinh_duyet: EDGE ? 'edge_that' : 'chromium_docker',
  trang_dich: url.replace(/^https?:\/\//, '').split(/[?#]/)[0],   // bo query (co the chua ma), sandbox khong co URL()
  phien_luu_luc: phien.luu_luc || '',
  kiem_luc: new Date().toISOString(),
  ghi_chu: trang_thai === 'da_dang_nhap' ? 'Puppeteer dung duoc phien dang nhap.'
    : trang_thai === 'phien_het_han' ? 'Chay lai dang_nhap/luu_phien_fb.js de lam moi phien.'
    : 'Facebook yeu cau xac minh: DUNG, dang nhap tay bang Edge (ho so dang_nhap/ho_so_edge) de xu ly roi luu lai phien.',
} }];
