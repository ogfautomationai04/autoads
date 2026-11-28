// Khop tung ad voi bai viet goc tren Page -> doc like/share/view cua BAI VIET.
// Port tu scripts/test_E_engagement.py (best_match) + recompute_E_from_raw.py (ket luan):
//  1) caption ad nam tron trong bai -> khop (contained)
//  2) doan chung dai nhat >= 50% caption VA bat dau gan dau caption (<= 15 ky tu) -> khop (lcs)
//     (doan chung o giua/cuoi = chi trung footer: ten brand, hotline -> KHONG tinh)
const cfg = $('Cấu hình').first().json.tuong_tac;
const st = $input.first().json;
if (st.khong_co_page) return [];
const norm = (s) => String(s || '').replace(/[\r\n]/g, ' ').replace(/[^\p{L}\p{M}\p{N}\s]/gu, ' ').replace(/\s+/g, ' ').trim().toLowerCase();
// Doan con chung dai nhat (giong SequenceMatcher.find_longest_match, autojunk=False): -> [do_dai, vi_tri_trong_a]
function lcs(a, b) {
  let best = 0, pos = 0;
  let prev = new Uint16Array(b.length + 1), cur = new Uint16Array(b.length + 1);
  for (let i = 1; i <= a.length; i++) {
    for (let j = 1; j <= b.length; j++) {
      if (a.charCodeAt(i - 1) === b.charCodeAt(j - 1)) {
        const v = prev[j - 1] + 1; cur[j] = v;
        if (v > best) { best = v; pos = i - v; }
      } else cur[j] = 0;
    }
    [prev, cur] = [cur, prev];
  }
  return [best, pos];
}
function bestMatch(adText, posts) {
  const n = norm(adText);
  if (n.length < 25) return [null, 0, 'ad_text_qua_ngan'];
  const texts = posts.map((p) => [p, norm(p.text)]).filter((x) => x[1]);
  if (!texts.length) return [null, 0, 'khong_khop'];
  for (const [p, t] of texts) if (t.includes(n)) return [p, 1, 'contained'];
  let bs = 0, bp = 0, bpost = null;
  for (const [p, t] of texts) { const [s, pos] = lcs(n, t); if (s > bs) { bs = s; bp = pos; bpost = p; } }
  const ratio = bs / n.length;
  if (ratio >= cfg.min_cov) return bp > 15 ? [null, ratio, 'khop_footer'] : [bpost, ratio, 'lcs'];
  return [null, ratio, 'khong_khop'];
}
const GHI_CHU_SO = 'Số của BÀI VIẾT trên Page (organic + mọi ad dùng chung bài), KHÔNG phải riêng ad';
const homNay = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Phnom_Penh' }).format(new Date());
return st.ads.map((ad) => {
  const startTs = Date.parse(ad.start_date + 'T00:00:00Z') / 1000;
  const [p, score, kind] = bestMatch(ad.noi_dung, st.posts);
  let tt, note;
  if (st.dung === 'page_rieng_tu' && !st.posts.length) { tt = 'Không đọc được'; note = st.nguon === 'puppeteer' ? 'Page giới hạn người xem, kể cả khi đăng nhập (không phải dark post)' : 'Page riêng tư, API không trả bài (không phải dark post)'; }
  else if (st.phien_loi && !st.posts.length && !st.so_trang) { tt = 'Chưa kết luận'; note = 'Phiên đăng nhập lỗi (' + (st.pup_trang_thai || '') + '), chưa đọc Page'; }
  else if (kind === 'contained' || kind === 'lcs') { tt = 'Có'; note = GHI_CHU_SO; }
  else if (kind === 'ad_text_qua_ngan') { tt = 'Chưa kết luận'; note = 'Caption quá ngắn để khớp'; }
  else if (st.dung === 'het_bai' || (st.oldest_ts && st.oldest_ts < startTs - cfg.margin_ngay * 86400)) {
    tt = 'Không khớp bài nào'; note = 'Đã tải bài trên Page đủ sâu nhưng không có bài trùng nội dung → nghi dark post (chưa kiểm chứng)';
  } else if (String(st.dung).startsWith('loi_api')) { tt = 'Chưa kết luận'; note = 'Lỗi API: ' + st.dung; }
  else { tt = 'Chưa kết luận'; note = 'Đã tải ' + st.posts.length + ' bài, chưa lùi tới ngày ad chạy (giới hạn ' + (st.nguon === 'puppeteer' ? (cfg.puppeteer_so_lan_cuon_toi_da || 25) + ' lần cuộn' : cfg.so_trang_moi_page + ' trang') + '/Page)'; }
  const co = tt === 'Có';
  return { json: {
    ad_library_id: ad.ad_library_id, page_id: st.page_id, page_name: st.page_name, ad_start_date: ad.start_date,
    engagement_trang_thai: tt, like: co ? p.reactionCount : '', share: co ? p.share_count : '', view: co ? p.videoViewCount : '',
    bai_viet_url: co ? p.url : '', engagement_ghi_chu: note, engagement_kiem_luc: homNay,
    kieu_khop: kind, diem: Math.round(score * 1000) / 1000, so_bai_da_tai: st.posts.length, so_trang: st.so_trang,
    dung_vi: st.dung, nguon_bai: st.nguon || 'scrapecreators', comment: co ? (p.comment_count ?? '') : '', credit_page: st.credit, credit_con_lai: st.credit_con_lai ?? '',
  } };
});
