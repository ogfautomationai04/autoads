// Loc "ad tieng Khmer" (giong scripts/kh_filter.py) - KHONG tin rieng tham so country=KH cua nha cung cap.
//  LOAI: landing page ten mien .vn (gom shopee.vn)
//  LOAI: khong co dau hieu Khmer nao
//  Dau hieu Khmer: chu Khmer trong ten Page/caption/CTA, ten mien .kh, chu Cambodia/Phnom Penh/..., so +855
const KH_SCRIPT = /[ក-៿᧠-᧿]/u;
const KH_LATIN = /\bcambodia\b|\bphnom\s*penh\b|\bsiem\s*reap\b|\bsihanoukville\b|\bbattambang\b|\+\s?855|\b855[\s.-]?\d{2}/i;
const host = (u) => {
  if (!u || u === 'N/A') return '';
  try { return new URL(u.includes('//') ? u : 'http://' + u).hostname.toLowerCase(); } catch (e) { return ''; }
};
const out = [];
for (const item of $input.all()) {
  const a = item.json;
  const txt = [a.page_name, a.body_text, a.cta_text].join(' ').replace(/N\/A/g, ' ');
  const h = host(a.link_url);
  const sig = [];
  if (KH_SCRIPT.test(txt)) sig.push('khmer_script');
  if (h.endsWith('.kh')) sig.push('kh_domain');
  if (KH_LATIN.test(txt)) sig.push('latin_cambodia_or_855');
  let loc = 'keep';
  if (h.endsWith('.vn')) loc = 'drop_vn_landing';
  else if (!sig.length) loc = 'drop_no_khmer_signal';
  if (loc === 'keep') out.push({ json: { ...a, dau_hieu_khmer: sig.join('|'), landing_host: h } });
}
return out;
