// Ghi ket qua tuong tac luot nay vao kho ad (giu nguyen moi truong khac).
const kho = $('Kho hiện tại').first().json.ads || [];
const kq = new Map($input.all().filter((i) => i.json.ad_library_id).map((i) => [String(i.json.ad_library_id), i.json]));
const K = ['engagement_trang_thai', 'like', 'share', 'view', 'bai_viet_url', 'engagement_ghi_chu', 'engagement_kiem_luc'];
const ads = kho.map((a) => {
  const r = kq.get(String(a.ad_library_id));
  if (!r) return a;
  const o = { ...a };
  for (const k of K) o[k] = r[k] ?? '';
  o.comment = r.comment ?? '';
  o.engagement_nguon = r.nguon_bai || '';
  return o;
});
const homNay = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Phnom_Penh' }).format(new Date());
const dem = {};
for (const r of kq.values()) dem[r.engagement_trang_thai] = (dem[r.engagement_trang_thai] || 0) + 1;
const credits = [...kq.values()].map((r) => r.credit_con_lai).filter((x) => x !== '');
return [{ json: { ads, cap_nhat_luc: new Date().toISOString(), hom_nay: homNay, so_ad_trong_kho: ads.length,
  so_ad_moi_luot_nay: 0, so_ad_thay_lai: 0, tuong_tac_luot_nay: dem, so_ad_kiem_luot_nay: kq.size,
  credit_con_lai: credits.length ? Math.min(...credits.map(Number)) : '' } }];
