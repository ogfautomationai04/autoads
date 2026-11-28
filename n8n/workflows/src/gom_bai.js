// Gom bai vua tai vao trang thai Page va quyet dinh tai tiep hay dung.
const cfg = $('Cấu hình').first().json.tuong_tac;
const st = { ...$('Trạng thái Page').itemMatching(0).json };
const r = $input.first().json || {};
st.so_trang += 1;
st.credit += Number(r.credits_charged ?? 1) || 0;
if (r.credits_remaining !== undefined) st.credit_con_lai = r.credits_remaining;
const posts = (r.posts || []).map((p) => ({
  id: p.id, url: p.url || p.permalink || '', text: String(p.text || '').slice(0, 4000),
  publishTime: p.publishTime, reactionCount: p.reactionCount ?? '', share_count: p.share_count ?? '',
  videoViewCount: p.videoViewCount ?? '',
}));
st.posts = st.posts.concat(posts);
st.cursor = r.cursor || '';
const times = st.posts.map((p) => Number(p.publishTime)).filter((x) => x > 0);
st.oldest_ts = times.length ? Math.min(...times) : null;
if (r.isPrivate || r.account_status === 'private') st.dung = 'page_rieng_tu';
else if (r.error || r.success === false) st.dung = 'loi_api: ' + String((r.error && (r.error.message || r.error)) || r.message || '').slice(0, 120);
else if (!posts.length || !st.cursor) st.dung = 'het_bai';
else if (st.oldest_ts && st.oldest_ts < st.min_start_ts - cfg.margin_ngay * 86400) st.dung = 'da_lui_qua_ngay_ad';
else if (st.so_trang >= cfg.so_trang_moi_page) st.dung = 'du_so_trang';
st.tiep = !st.dung;
return [{ json: st }];
