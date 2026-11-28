// Doc ket qua AI bo sung -> cac truong insight + angle v3.1 da kiem tu dong.
// __CHUAN_HOA_MOI__
return $input.all().map((item, i) => {
  const goc = $('Tạo prompt bổ sung').itemMatching(i).json;
  const d = item.json || {};
  const msg = ((d.choices || [])[0] || {}).message || {};
  const u = d.usage || {};
  let r = null, loi = '';
  try { const t = String(msg.content || ''); r = JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1)); }
  catch (e) { loi = 'khong doc duoc JSON tu AI'; }
  if (d.error) loi = String(d.error.message || JSON.stringify(d.error)).slice(0, 200);
  const out = { ad_library_id: goc.ad_library_id, khoa_noi_dung: goc.khoa_noi_dung, ai_token_vao: u.prompt_tokens || 0, ai_token_ra: u.completion_tokens || 0, ai_loi: loi };
  if (r && !loi) Object.assign(out, chuanHoaMoi(r, goc.category, goc.caption_sach));
  return { json: out };
});
