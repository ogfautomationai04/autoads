// Ghi truong insight + angle v3.1 vao kho. Mot ket qua duoc gan cho moi ad cung creative (cung caption).
// __CHUAN_HOA_MOI__
const kho = $('Kho hiện tại').first().json.ads || [];
const khoaOf = (t) => String(t || '').normalize('NFC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '').slice(0, 160);
const kq = new Map($input.all().filter((i) => i.json.ad_library_id && i.json.angle_v31_trang_thai !== undefined).map((i) => [String(i.json.ad_library_id), i.json]));
const theoKhoa = new Map();
for (const r of kq.values()) if (r.khoa_noi_dung) theoKhoa.set(r.khoa_noi_dung, r);
const ads = kho.map((a) => {
  let r = kq.get(String(a.ad_library_id));
  if (!r && !a.angle_v31_trang_thai) r = theoKhoa.get(khoaOf(a.noi_dung));   // ad trung caption voi ad vua duoc phan tich
  if (!r) return a;
  const o = { ...a };
  for (const k of KEYS_MOI) o[k] = r[k] ?? '';
  return o;
});
const all = $input.all().map((i) => i.json).filter((j) => j.ad_library_id);
const homNay = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Phnom_Penh' }).format(new Date());
const dem = (f) => all.filter(f).length;
return [{ json: { ads, cap_nhat_luc: new Date().toISOString(), hom_nay: homNay, so_ad_trong_kho: ads.length,
  so_ad_moi_luot_nay: 0, so_ad_thay_lai: 0,
  bo_sung: { so_creative_gui_ai: all.length, so_ad_duoc_gan: ads.filter((a) => a.angle_v31_trang_thai).length,
    so_loi_ai: dem((j) => j.ai_loi), so_angle_da_kiem: dem((j) => j.angle_v31_trang_thai === 'da_kiem_tu_dong'),
    so_angle_can_xem: dem((j) => j.angle_v31_trang_thai === 'can_xem_lai'),
    so_gia_tri_ngoai_danh_muc: dem((j) => j.phan_tich_loi), so_lech_nganh: dem((j) => j.nganh_lech),
    token_vao: all.reduce((s, j) => s + (j.ai_token_vao || 0), 0), token_ra: all.reduce((s, j) => s + (j.ai_token_ra || 0), 0) } } }];
