// Chon creative my pham / TPCN can gan truong insight + angle v3.1 (chua co, hoac can chay lai).
// Khu trung: moi creative (cung caption) chi gui AI MOT lan; ket qua gan lai cho cac ad cung creative.
const cfg = $('Cấu hình').first().json;
const pt = cfg.phan_tich || {};
const SYSTEM = __PROMPT_BO_SUNG__;
const sach = (t) => String(t || '').normalize('NFC').replace(/[​-‍⁠﻿­]/g, '');
const khoaOf = (t) => sach(t).toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '').slice(0, 160);
const ads = $('Kho hiện tại').first().json.ads || [];
const can = ads.filter((a) => ['my_pham', 'tpcn'].includes(a.category) && a.ai_relevance !== 'irrelevant'
  && (pt.lam_lai_tat_ca || !a.sub_category || !a.angle_v31_trang_thai));
const theoKhoa = new Map();
for (const a of can) {
  const k = khoaOf(a.noi_dung) || ('id:' + a.ad_library_id);
  if (!theoKhoa.has(k)) theoKhoa.set(k, a);
}
const lay = [...theoKhoa.entries()].slice(0, Number(pt.so_ad_toi_da) || 300);
if (!lay.length) return [{ json: { khong_co_ad: true } }];
return lay.map(([k, a]) => ({ json: { ad_library_id: a.ad_library_id, category: a.category, khoa_noi_dung: k,
  caption_sach: sach(a.noi_dung), ai_body: {
  model: cfg.ai_model, temperature: 0, stream: false, max_tokens: cfg.ai_tat_thinking ? 3000 : 6000,
  response_format: { type: 'json_object' },
  messages: [{ role: 'system', content: SYSTEM }, { role: 'user', content: JSON.stringify({
    nganh: a.category, page_name: a.page_name, caption: sach(a.noi_dung), cta: a.cta, media_type: a.media }) }],
  ...(cfg.ai_tat_thinking ? { thinking: { type: 'disabled' } } : {}),
} } }));
