// Cham diem tu khoa tu kho (cung cong thuc toi_uu_keyword/tinh_diem_keyword.py). Khong goi API.
// Vao: kho (node __KHO_NODE__, thay luc build); $('Cấu hình').tu_khoa = danh sach dang dung.
// Ra: de_xuat (toi da 30), mac_dinh (top 20 may chon), san_pham (ung vien chua thu tren Meta), html cho form.
const C = { W_TY_LE: 0.5, W_SO: 0.3, W_GAN: 0.2, CAP_SO: 30, CAP_GAN: 10, NGAY_GAN: 60,
  TOP: 30, CHON: 20, MIN_PHU_HOP: 2, MIN_AD_DANH_GIA: 5, SP_MIN: 3, SP_TOP: 10 };
const ads = $('__KHO_NODE__').first().json.ads || [];   // kho sau khi gop (luot quet) hoac kho doc tu file (chay tay)
const dangDung = ($('Cấu hình').first().json.tu_khoa || []).map(String);   // Cau hinh da doc keyword_chon.json

const now = Date.now();
const tachTu = (a) => String(a.tu_khoa || '').split('|').map((s) => s.trim()).filter(Boolean);
const ganDay = (a) => { const t = Date.parse(a.start_date); return !isNaN(t) && (now - t) / 86400000 <= C.NGAY_GAN; };
function diem(L) {
  const rel = L.filter((a) => a.ai_relevance === 'relevant');
  const ty = L.length ? rel.length / L.length : 0;
  const gan = rel.filter(ganDay).length;
  const d = 100 * (C.W_TY_LE * ty + C.W_SO * Math.min(rel.length / C.CAP_SO, 1) + C.W_GAN * Math.min(gan / C.CAP_GAN, 1));
  return { so_ad: L.length, so_phu_hop: rel.length, ty_le_phu_hop: Math.round(ty * 100) / 100, ad_gan_day: gan,
    so_trang: new Set(L.map((a) => a.page_name).filter(Boolean)).size, diem: Math.round(d * 10) / 10 };
}

const theoTu = new Map();
for (const a of ads) for (const k of tachTu(a)) { if (!theoTu.has(k)) theoTu.set(k, []); theoTu.get(k).push(a); }
for (const k of dangDung) if (!theoTu.has(k)) theoTu.set(k, []);

const rows = [];
for (const [k, L] of theoTu) {
  const s = diem(L);
  const dung = dangDung.includes(k);
  const chuaDu = dung && s.so_ad < C.MIN_AD_DANH_GIA;   // tu dang dung nhung kho chua du ad de danh gia -> giu lai
  if (!dung && s.so_phu_hop < C.MIN_PHU_HOP) continue;
  rows.push({ keyword: k, ...s, dang_dung: dung, chua_du_du_lieu: chuaDu });
}
rows.sort((a, b) => b.diem - a.diem || b.so_phu_hop - a.so_phu_hop);
const de_xuat = rows.slice(0, C.TOP);
for (const r of rows.slice(C.TOP)) if (r.chua_du_du_lieu) de_xuat.push(r);   // khong de mat tu chua du du lieu
const mac_dinh = [...de_xuat.filter((r) => r.chua_du_du_lieu), ...de_xuat.filter((r) => !r.chua_du_du_lieu)]
  .slice(0, C.CHON).map((r) => r.keyword);
de_xuat.forEach((r, i) => { r.hang = i + 1; r.chon_mac_dinh = mac_dinh.includes(r.keyword); });

// Ung vien ten san pham / thuong hieu: CHI GOI Y, khong tu dua vao luot chay (moi lan tim ton phi SearchAPI)
const daCo = new Set([...theoTu.keys()].map((k) => k.toLowerCase()));
const sp = new Map(), tenGoc = new Map();
for (const a of ads) for (const f of ['thuong_hieu', 'ten_san_pham']) {
  const v = String(a[f] || '').trim(); if (v.length < 3) continue;
  const key = v.toLowerCase(); if (daCo.has(key)) continue;
  if (!tenGoc.has(key)) tenGoc.set(key, v);
  if (!sp.has(key)) sp.set(key, []); sp.get(key).push(a);
}
const san_pham = [...sp].map(([key, L]) => ({ keyword: tenGoc.get(key), ...diem(L) }))
  .filter((r) => r.so_phu_hop >= C.SP_MIN).sort((a, b) => b.diem - a.diem).slice(0, C.SP_TOP);

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const td = 'style="padding:4px 8px;border-bottom:1px solid #ddd;text-align:left"';
const bang = (L, cot) => '<table style="border-collapse:collapse;font-size:13px;width:100%"><tr>' +
  cot.map((c) => `<th ${td}>${c[0]}</th>`).join('') + '</tr>' +
  L.map((r) => '<tr>' + cot.map((c) => `<td ${td}>${esc(c[1](r))}</td>`).join('') + '</tr>').join('') + '</table>';
const html = '<p><b>Đề xuất từ khoá</b> (điểm = 50% tỷ lệ ad phù hợp + 30% số ad phù hợp + 20% ad mới 60 ngày). ' +
  '"Chưa đủ dữ liệu" = từ đang dùng nhưng kho còn dưới ' + C.MIN_AD_DANH_GIA + ' ad, máy giữ lại để đo tiếp.</p>' +
  bang(de_xuat, [['#', (r) => r.hang], ['Từ khoá', (r) => r.keyword], ['Điểm', (r) => r.diem], ['Ad phù hợp', (r) => r.so_phu_hop + '/' + r.so_ad],
    ['Mới 60 ngày', (r) => r.ad_gan_day], ['Máy chọn', (r) => (r.chon_mac_dinh ? '✓' : '')],
    ['Ghi chú', (r) => (r.chua_du_du_lieu ? 'chưa đủ dữ liệu' : r.dang_dung ? 'đang dùng' : '')]]) +
  (san_pham.length ? '<p style="margin-top:14px"><b>Gợi ý tên sản phẩm / thương hiệu</b> (chưa thử trên Meta, máy không tự chọn; ' +
    'muốn dùng thì gõ thêm vào ô bên dưới — mỗi từ tốn phí SearchAPI):</p>' +
    bang(san_pham, [['Tên', (r) => r.keyword], ['Ad phù hợp', (r) => r.so_phu_hop + '/' + r.so_ad], ['Điểm', (r) => r.diem]]) : '');

return [{ json: { luc: new Date().toISOString(), so_ad_kho: ads.length, dang_dung: dangDung,
  de_xuat, mac_dinh, mac_dinh_text: mac_dinh.join('\n'), san_pham, html } }];
