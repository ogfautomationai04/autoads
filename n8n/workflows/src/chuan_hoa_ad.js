// Chuan hoa ket qua SearchAPI -> 1 item / ad (giong Convert-Ad trong scripts/test_B_searchapi.ps1).
// Gop ad trung ID giua cac tu khoa.
const kws = $('Tách từ khoá').all().map((i) => i.json.keyword);
const NA = (v) => (v === null || v === undefined || String(v).trim() === '' ? 'N/A' : String(v));
const toDate = (v) => {
  if (v === null || v === undefined || v === '') return 'N/A';
  const s = String(v);
  return /^\d{9,11}$/.test(s) ? new Date(Number(s) * 1000).toISOString().slice(0, 10) : s.slice(0, 10);
};
const byId = new Map();
$input.all().forEach((item, idx) => {
  let kw = ((item.json.search_parameters || {}).q) || '';
  if (!kw) { try { kw = $('Tách từ khoá').itemMatching(idx).json.keyword; } catch (e) { kw = kws[idx] || ''; } }
  for (const ad of item.json.ads || []) {
    const s = ad.snapshot || {};
    const cards = s.cards || [], imgs = s.images || [], vids = s.videos || [];
    const body = (s.body && s.body.text) || (cards[0] || {}).body || '';
    const id = ad.ad_archive_id;
    if (!id) continue;
    if (byId.has(id)) {
      const o = byId.get(id);
      if (!o.tu_khoa.split(' | ').includes(kw)) o.tu_khoa += ' | ' + kw;
      continue;
    }
    byId.set(id, {
      ad_library_id: String(id),
      ad_url: 'https://www.facebook.com/ads/library/?id=' + id,
      page_id: NA(ad.page_id),
      page_name: NA(ad.page_name),
      body_text: NA(body),
      media_type: vids.length ? 'video' : imgs.length ? 'image' : cards.length ? 'carousel' : 'N/A',
      start_date: toDate(ad.start_date),
      end_date: toDate(ad.end_date),
      is_active: NA(ad.is_active),
      platforms: NA((ad.publisher_platform || []).join(',')),
      cta_type: NA(s.cta_type),
      cta_text: NA(s.cta_text),
      link_url: NA(s.link_url || (cards[0] || {}).link_url),
      tu_khoa: kw,
      nguon: 'searchapi',
      thu_thap_luc: new Date().toISOString(),
    });
  }
});
return [...byId.values()].map((j) => ({ json: j }));
