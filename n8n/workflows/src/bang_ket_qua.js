// Bang ket qua cho Marketing: ad giu lai (my pham / TPCN) len dau.
const rank = { relevant: 0, borderline: 1, irrelevant: 2, '': 3 };
const rows = $input.all().filter((i) => i.json.ad_library_id).map((i) => {
  const a = i.json;
  const giu = a.verify_status === 'ok' && ['my_pham', 'tpcn'].includes(a.category) && a.ai_relevance !== 'irrelevant';
  return {
    giu_lai: giu ? 'co' : 'khong',
    ad_library_id: a.ad_library_id, ad_url: a.ad_url, page_name: a.page_name,
    noi_dung_quang_cao: a.body_text,
    category: a.category || '', ai_relevance: a.ai_relevance || '', product_group: a.product_group || '',
    confidence: a.confidence ?? '', ly_do_ai: a.reason || '',
    id_con_tren_ad_library: a.verify_status, co_phan_phoi_o_KH: a.o_cam,
    dau_hieu_khmer: a.dau_hieu_khmer, tu_khoa: a.tu_khoa,
    ngay_bat_dau: a.start_date, dang_chay: a.is_active, nen_tang: a.platforms,
    cta: a.cta_text, landing: a.link_url, media: a.media_type,
    kiem_luc: a.kiem_luc, ghi_chu: [a.ghi_chu_kiem, a.ai_loi].filter(Boolean).join('; '),
  };
});
rows.sort((x, y) => (x.giu_lai === 'co' ? 0 : 1) - (y.giu_lai === 'co' ? 0 : 1)
  || (rank[x.ai_relevance] ?? 3) - (rank[y.ai_relevance] ?? 3)
  || (Number(y.confidence) || 0) - (Number(x.confidence) || 0));
return rows.map((json) => ({ json }));
