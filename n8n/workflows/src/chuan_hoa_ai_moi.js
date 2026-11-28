// Kiem va chuan hoa cac truong insight AI (sub_category, nhu cau, USP, hook, gia, ANGLE codebook v3.1...).
// Gia tri ngoai danh muc -> bo, ghi vao phan_tich_loi. SPEC sinh tu workflows/phan_tich_spec.py (mot nguon duy nhat).
const SPEC = __SPEC__;
const KEYS_MOI = ['sub_category', 'category_2', 'nganh_lech', 'nhu_cau', 'doi_tuong', 'pain_point', 'ten_san_pham', 'thuong_hieu',
  'usp', 'loai_usp', 'angle', 'angle_v31', 'angle_v31_co_mat', 'angle_v31_trang_thai', 'angle_bang_chung',
  'hook', 'loai_hook', 'gia', 'gia_goc', 'tien_te', 'uu_dai', 'phan_tich_luc', 'phan_tich_loi', 'khoa_noi_dung'];
const ZW_RE = /[​-‍⁠﻿­]/g;
// So khop trich dan: bo khoang trang va ky tu zero-width, giu nguyen chu Khmer
const chuanKhop = (s) => String(s || '').normalize('NFC').replace(ZW_RE, '').replace(/\s+/g, '');
function chuanHoaMoi(r, nganhCu, caption) {
  const loi = [];
  const txt = (v, n) => String(v ?? '').replace(/\s+/g, ' ').trim().slice(0, n);
  const mot = (v, dict) => { v = txt(v, 60); if (!v) return ''; if (dict[v]) return v; loi.push(v); return dict.khac ? 'khac' : ''; };
  const ds = (v, dict) => {
    const a = (Array.isArray(v) ? v : String(v ?? '').split(/[|,]/)).map((s) => txt(s, 60)).filter(Boolean);
    a.filter((x) => !dict[x]).forEach((x) => loi.push(x));
    return [...new Set(a.filter((x) => dict[x]))].join('|');
  };
  const so = (v) => { const s = String(v ?? '').replace(/[$៛,\s]|usd|khr|riel/gi, ''); return s === '' || s === 'null' || isNaN(Number(s)) ? '' : Number(s); };
  let sub = txt(r.sub_category, 60);
  if (sub.includes('/')) sub = sub.split('/').pop();   // AI doi khi tra ca duong dan "tpcn/tieu_hoa/men_vi_sinh"
  if (!SPEC.sub[sub]) { if (sub) loi.push(sub); sub = nganhCu === 'tpcn' ? 'tpcn_khac' : 'my_pham_khac'; }
  const tt = String(r.tien_te ?? '').toUpperCase();
  const gia = so(r.gia);

  // ---- ANGLE codebook v3.1: nhan chinh + tap nhan co mat + trich dan tren tung nhan ----
  const MAS = Object.keys(SPEC.angle);
  let chinh = String(r.angle_chinh ?? '').trim().toUpperCase();
  let coRaw = Array.isArray(r.angle_co_mat) ? r.angle_co_mat : String(r.angle_co_mat ?? '').split(/[|;,]/);
  const co = [...new Set(coRaw.map((x) => String(x).trim().toUpperCase()).filter(Boolean))];
  let bc = r.angle_bang_chung || {};
  if (typeof bc === 'string') { try { bc = JSON.parse(bc); } catch (e) { bc = {}; loi.push('bang_chung_khong_doc_duoc'); } }
  if (!MAS.includes(chinh)) { if (chinh) loi.push('angle_ma_la:' + chinh); else loi.push('chinh_trong'); chinh = ''; }
  co.filter((x) => !MAS.includes(x)).forEach((x) => loi.push('angle_ma_la:' + x));
  const cok = co.filter((x) => MAS.includes(x));
  if (chinh && !cok.includes(chinh)) { cok.unshift(chinh); loi.push('chinh_khong_trong_co_mat'); }
  if (cok.includes('NOINFO') && cok.length > 1) loi.push('noinfo_di_kem_ma_khac');
  const capN = chuanKhop(caption);
  for (const m of cok) {
    if (m === 'NOINFO') continue;   // NOINFO khong can trich dan
    const q = bc[m];
    if (!q) { loi.push('thieu_trich:' + m); continue; }
    if (capN && !capN.includes(chuanKhop(q))) loi.push('trich_khong_khop:' + m);
  }
  const angleOk = !!chinh && loi.filter((x) => x.startsWith('angle') || x.startsWith('trich') || x.startsWith('thieu') || x.startsWith('chinh') || x.startsWith('noinfo') || x.startsWith('bang')).length === 0;
  const bcLoc = {}; cok.forEach((m) => { if (bc[m]) bcLoc[m] = String(bc[m]); });

  return {
    sub_category: sub, category_2: SPEC.sub[sub].cat,
    nganh_lech: nganhCu && SPEC.sub[sub].nganh !== nganhCu ? SPEC.sub[sub].nganh : '',   // AI xep khac nganh cu: KHONG ghi de category
    nhu_cau: ds(r.nhu_cau, SPEC.nhu_cau), doi_tuong: ds(r.doi_tuong, SPEC.doi_tuong),
    pain_point: txt(r.pain_point, 160), ten_san_pham: txt(r.ten_san_pham, 120), thuong_hieu: txt(r.thuong_hieu, 80),
    usp: txt(r.usp, 200), loai_usp: ds(r.loai_usp, SPEC.loai_usp),
    angle: chinh, angle_v31: chinh ? SPEC.angle[chinh] : '', angle_v31_co_mat: cok.join(';'),
    angle_v31_trang_thai: angleOk ? 'da_kiem_tu_dong' : 'can_xem_lai', angle_bang_chung: JSON.stringify(bcLoc),
    hook: txt(r.hook, 200), loai_hook: mot(r.loai_hook, SPEC.loai_hook),
    gia: gia !== '' && gia > 0 ? gia : '', gia_goc: so(r.gia_goc) || '',
    tien_te: gia !== '' && gia > 0 && ['USD', 'KHR'].includes(tt) ? tt : '',
    uu_dai: ds(r.uu_dai, SPEC.uu_dai),
    phan_tich_luc: new Date().toISOString().slice(0, 10), phan_tich_loi: loi.slice(0, 8).join('|'),
  };
}
