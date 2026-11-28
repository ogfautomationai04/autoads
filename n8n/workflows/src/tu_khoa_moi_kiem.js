// Kiem tu khoa moi AI goi y: dem so ad trong kho co chua tu do trong caption -> chi giu tu co bang chung.
// Ra: ket qua cham diem + tu_moi [{keyword, nghia, so_ad, so_phu_hop, ty_le_phu_hop, so_trang}]. May KHONG tu chon tu moi.
const C = { MIN_PHU_HOP: 3, MIN_TY_LE: 0.6, TOP: 10 };
const goc = $('Tìm từ khoá mới').first().json;
const { ai_body, tu_da_dung, ...cd } = goc;
const ads = $('__KHO_NODE__').first().json.ads || [];
let goiY = [], loi = '';
try {
  const r = $input.first().json || {};
  if (r.error) throw new Error(typeof r.error === 'string' ? r.error : (r.error.message || 'lỗi gọi AI'));
  let t = String((((r.choices || [])[0] || {}).message || {}).content || '').trim();
  t = t.replace(/^```(?:json)?\s*/i, '').replace(/```\s*$/, '');
  const o = JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1));
  goiY = Array.isArray(o.tu_khoa) ? o.tu_khoa : [];
} catch (e) { loi = String(e.message || e).slice(0, 200); }

const thuong = (s) => String(s || '').toLowerCase();
const daDung = new Set((tu_da_dung || []).map(thuong));
const daThay = new Set();
const tu_moi = [];
for (const g of goiY) {
  const k = String((g && g.tu) || '').trim();
  const kk = thuong(k);
  if (k.length < 2 || k.length > 40 || daDung.has(kk) || daThay.has(kk) || /[0-9$]/.test(k)) continue;
  daThay.add(kk);
  const L = ads.filter((a) => thuong(a.noi_dung).includes(kk));
  const rel = L.filter((a) => a.ai_relevance === 'relevant');
  const ty = L.length ? rel.length / L.length : 0;
  if (rel.length < C.MIN_PHU_HOP || ty < C.MIN_TY_LE) continue;
  tu_moi.push({ keyword: k, nghia: String((g && g.nghia) || '').trim(), so_ad: L.length, so_phu_hop: rel.length,
    ty_le_phu_hop: Math.round(ty * 100) / 100, so_trang: new Set(rel.map((a) => a.page_name).filter(Boolean)).size });
}
tu_moi.sort((a, b) => b.so_phu_hop - a.so_phu_hop || b.ty_le_phu_hop - a.ty_le_phu_hop);
return [{ json: { ...cd, tu_moi: tu_moi.slice(0, C.TOP),
  tu_moi_ghi_chu: { ai_goi_y: goiY.length, qua_kiem: tu_moi.length, loi_ai: loi,
    dieu_kien: 'có trong caption ≥ ' + C.MIN_PHU_HOP + ' ad phù hợp và ≥ ' + (C.MIN_TY_LE * 100) + '% ad chứa từ là phù hợp' } } }];
