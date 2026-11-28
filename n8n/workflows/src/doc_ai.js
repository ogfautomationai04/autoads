// Doc ket qua DeepSeek, gop vao ad goc (ca truong insight + angle v3.1 da kiem tu dong).
// __CHUAN_HOA_MOI__
return $input.all().map((item, i) => {
  const ad = { ...$('Tạo prompt AI').itemMatching(i).json };
  delete ad.ai_body;
  const d = item.json || {};
  const msg = ((d.choices || [])[0] || {}).message || {};
  const u = d.usage || {};
  let r = {}, loi = '';
  try {
    const t = String(msg.content || '');
    r = JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1));
  } catch (e) { loi = 'khong doc duoc JSON tu AI'; }
  if (d.error) loi = String(d.error.message || JSON.stringify(d.error)).slice(0, 200);
  return { json: { ...ad,
    ai_relevance: r.relevance || '', category: r.category || '', product_group: r.product_group || '',
    is_b2b: r.is_b2b ?? '', language: r.language || '', content_label: r.content_label || '',
    text_quality: r.text_quality || '', confidence: r.confidence ?? '', reason: r.reason || '',
    cong_dung: Array.isArray(r.cong_dung) ? r.cong_dung.join('|') : (r.cong_dung || ''),
    thong_diep_chinh: r.thong_diep_chinh || '', co_khuyen_mai: r.co_khuyen_mai ?? '',
    ...(['my_pham', 'tpcn'].includes(r.category) ? chuanHoaMoi(r, r.category, ad.caption_sach || ad.body_text) : {}),
    ai_token_vao: u.prompt_tokens || 0, ai_token_ra: u.completion_tokens || 0, ai_loi: loi } };
});
