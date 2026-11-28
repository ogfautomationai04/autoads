// Tong hop tu kho ad -> 8 dashboard insight + bang cho Google Sheets.
// Chi tinh tren ad GIU LAI: AI xep my_pham / tpcn va khong "irrelevant".
// Phan loai 3 cap Nganh -> Category -> Subcategory va cac truong insight: SPEC (workflows/phan_tich_spec.py).
const SPEC = __SPEC__;
const k = $input.first().json;
const cfg = (() => { try { return $('Cấu hình').first().json; } catch (e) { return {}; } })();
const W = Object.assign({ trong_so: { nhu_cau: 20, duy_tri: 25, nhan_rong: 20, khac_biet_usp: 15, gia_offer: 10, canh_tranh: 10 },
  so_ad_toi_thieu: 2, nguong: { uu_tien: 75, tiem_nang: 60, theo_doi: 45 } }, cfg.win_score || {});
const homNay = k.hom_nay;
const CACH = { review: 'Review', testimonial: 'Cảm nhận khách hàng', gioi_thieu_cong_dung: 'Giới thiệu công dụng', khuyen_mai: 'Khuyến mãi',
  tu_van: 'Tư vấn', su_kien_thuong_hieu: 'Sự kiện / thương hiệu', khac: 'Khác' };
const MEDIA = { video: 'Video', image: 'Ảnh', carousel: 'Carousel (nhiều ảnh)' };
const NG = SPEC.nganh;
const CHUA = 'Chưa phân tích';
const ngay = (s) => { const d = new Date(String(s || '').slice(0, 10) + 'T00:00:00Z'); return isNaN(d) ? null : d; };
const tat = (s, n) => { s = String(s || '').replace(/\s+/g, ' ').trim(); return s.length > n ? s.slice(0, n - 1) + '…' : s; };
const pct = (n, d) => Math.round((n * 1000) / Math.max(1, d)) / 10;
const tags = (v) => String(v || '').split('|').filter(Boolean);
const median = (xs) => { const a = xs.filter((x) => typeof x === 'number' && !isNaN(x)).sort((p, q) => p - q); if (!a.length) return null; const m = a.length >> 1; return a.length % 2 ? a[m] : Math.round(((a[m - 1] + a[m]) / 2) * 10) / 10; };
const dem = (arr, f) => { const m = new Map(); for (const a of arr) for (const key of [].concat(f(a)).filter((x) => x !== '' && x !== null && x !== undefined)) m.set(key, (m.get(key) || 0) + 1); return [...m.entries()].sort((x, y) => y[1] - x[1]); };
const top1 = (arr, f) => (dem(arr, f)[0] || [])[0] || '';
const so = (v) => (v === '' || v === null || v === undefined || isNaN(Number(v)) ? null : Number(v));
const lbl = (dict, c) => (c ? dict[c] || c : '');
const normTen = (s) => String(s || '').toLowerCase().normalize('NFKC').replace(/[^\p{L}\p{N}]+/gu, '');
// percentile 0-100 trong tap so sanh (hang trung binh cho gia tri bang nhau)
const pctRank = (vals) => { const a = vals.filter((v) => v !== null); return (v) => (v === null || !a.length ? null
  : Math.round((100 * (a.filter((x) => x < v).length + 0.5 * a.filter((x) => x === v).length)) / a.length)); };

const all = k.ads || [];
const giu = all.filter((a) => ['my_pham', 'tpcn'].includes(a.category) && a.ai_relevance !== 'irrelevant');
// Ngay moc = lan cuoi he thong thay ad (snapshot). So ngay chay = tu ngay bat dau den moc.
const ngayMoc = giu.reduce((m, a) => ((a.lan_cuoi_thay || '') > m ? a.lan_cuoi_thay : m), '') || homNay;
for (const a of giu) {
  const s = ngay(a.start_date), e = ngay(a.lan_cuoi_thay);
  a._tuoi = s && e ? Math.max(0, Math.round((e - s) / 86400000)) + 1 : null;
  a._sub = SPEC.sub[a.sub_category] ? a.sub_category : '';
  a._cat = a._sub ? SPEC.sub[a._sub].cat : '';
  a._subL = a._sub ? SPEC.sub[a._sub].nhan : CHUA;
  a._catL = a._cat ? SPEC.cat[a._cat].nhan : CHUA;
  a._ngMa = a._sub ? SPEC.sub[a._sub].nganh : a.category;   // nganh theo subcategory (AI xep khac nganh cu -> theo subcategory, dem o kpi.lech_nganh)
  a._ng = NG[a._ngMa] || a._ngMa;
  a._like = a.engagement_trang_thai === 'Có' ? so(a.like) : null;
  a._ang = a.angle_v31 || '';   // angle codebook v3.1 (ten tieng Viet); rong = chua du dong thuan / chua kiem
}
// Tinh toan bo dashboard cho 1 tap ad (tat ca / tung nganh) -> bo loc Nganh tren dashboard dung so tinh lai, khong chi an dong.
function tinh(giu) {
const ph = giu.filter((a) => a._sub);   // ad da co truong insight AI
const N = giu.length, NP = ph.length;

// ===== 02 MARKET TREND (theo nhom tuoi ad, KHONG phai chuoi thoi gian) =====
const moc = ngay(ngayMoc);
const tuoiNgay = (a) => { const s = ngay(a.start_date); return s ? Math.round((moc - s) / 86400000) : null; };
const moi30 = (a) => { const t = tuoiNgay(a); return t !== null && t <= 30; };
const thang = []; { const d = new Date(moc); for (let i = 5; i >= 0; i--) { const x = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() - i, 1)); thang.push(x.toISOString().slice(0, 7)); } }
const nMoi = giu.filter(moi30).length, nCu = N - nMoi;
const xuHuong = dem(giu, (a) => a._cat || '_').map(([c]) => {
  const ds = giu.filter((a) => (a._cat || '_') === c);
  const m = ds.filter(moi30).length, cu = ds.length - m;
  const tyMoi = pct(m, nMoi), tyCu = pct(cu, nCu);
  const r = tyCu ? tyMoi / tyCu : (m ? 9 : 1);
  return { category: c === '_' ? CHUA : SPEC.cat[c].nhan, nganh: c === '_' ? '' : NG[SPEC.cat[c].nganh], so_ad: ds.length,
    ad_moi_30_ngay: m, page_ad_moi: new Set(ds.filter(moi30).map((a) => a.page_id)).size, ty_trong_ad_moi: tyMoi, ty_trong_ad_cu: tyCu,
    tin_hieu: m < 3 && cu < 3 ? 'Ít dữ liệu' : r >= 1.25 ? 'Tăng tỷ trọng' : r <= 0.8 ? 'Giảm tỷ trọng' : 'Ổn định',
    theo_thang: thang.map((t) => ds.filter((a) => String(a.start_date).slice(0, 7) === t).length) };
}).sort((x, y) => y.so_ad - x.so_ad);

// ===== 03 PRODUCT: cay Nganh -> Category -> Subcategory =====
const cay = Object.keys(NG).map((ng) => {
  const dsNg = giu.filter((a) => a._ngMa === ng);
  const cats = dem(dsNg, (a) => a._cat || '_').map(([c, n]) => {
    const dsC = dsNg.filter((a) => (a._cat || '_') === c);
    return { ma: c, category: c === '_' ? CHUA : SPEC.cat[c].nhan, so_ad: n, ty_le: pct(n, N),
      page: new Set(dsC.map((a) => a.page_id)).size,
      sub: dem(dsC, (a) => a._sub || '_').map(([s, m]) => {
        const dsS = dsC.filter((a) => (a._sub || '_') === s);
        return { ma: s, subcategory: s === '_' ? CHUA : SPEC.sub[s].nhan, so_ad: m, ty_le: pct(m, N),
          page: new Set(dsS.map((a) => a.page_id)).size, tuoi_trung_vi: median(dsS.map((a) => a._tuoi)) };
      }) };
  }).sort((x, y) => (x.ma === '_') - (y.ma === '_') || y.so_ad - x.so_ad);
  return { nganh: NG[ng], so_ad: dsNg.length, ty_le: pct(dsNg.length, N), category: cats };
});

// San pham: thuong hieu + subcategory (khong co thuong hieu -> Page + subcategory)
const spMap = new Map();
for (const a of ph) {
  const b = normTen(a.thuong_hieu);
  const key = (b ? 'b:' + b : 'p:' + a.page_id) + '|' + a._sub;
  if (!spMap.has(key)) spMap.set(key, { key, ads: [] });
  spMap.get(key).ads.push(a);
}
// Thi truong theo subcategory: so nguoi ban (thuong hieu / Page) va so ad
const banTheoSub = new Map();
for (const sp of spMap.values()) { const s = sp.ads[0]._sub; banTheoSub.set(s, (banTheoSub.get(s) || 0) + 1); }
const nhuCauDem = new Map(dem(ph, (a) => tags(a.nhu_cau).filter((t) => t !== 'khac')));
const sanPham = [...spMap.values()].map((sp) => {
  const ds = sp.ads, a0 = ds[0];
  const ten = top1(ds, (a) => a.ten_san_pham) || top1(ds, (a) => a.thuong_hieu) || a0.page_name;
  const nc = top1(ds, (a) => tags(a.nhu_cau).filter((t) => t !== 'khac'));
  const usp = top1(ds, (a) => tags(a.loai_usp).filter((t) => t !== 'khong_co'));
  // do hiem cua loai USP trong subcategory, chi tinh tren ad cua san pham KHAC
  const khac = ph.filter((a) => a._sub === a0._sub && !ds.includes(a) && a.loai_usp);
  // khong co san pham khac cung subcategory -> khong co gi de so -> N/A (khong cho 100)
  const hiem = usp ? (khac.length ? 1 - khac.filter((a) => tags(a.loai_usp).includes(usp)).length / khac.length : null) : 0;
  const coGia = ds.some((a) => so(a.gia));
  const loaiUD = new Set(ds.flatMap((a) => tags(a.uu_dai)).filter((t) => t !== 'khong_co'));
  return { key: sp.key, ten_san_pham: ten, thuong_hieu: top1(ds, (a) => a.thuong_hieu), page_name: top1(ds, (a) => a.page_name),
    page_id: a0.page_id, sub: a0._sub, subcategory: a0._subL, category: a0._catL, nganh: a0._ng,
    so_ad: ds.length, so_page: new Set(ds.map((a) => a.page_id)).size, tuoi_trung_vi: median(ds.map((a) => a._tuoi)),
    tuoi_max: Math.max(0, ...ds.map((a) => a._tuoi || 0)),
    nhu_cau_chinh: lbl(SPEC.nhu_cau, nc), loai_usp_chinh: lbl(SPEC.loai_usp, usp),
    ads: ds,
    _raw: { nhu_cau: nc ? nhuCauDem.get(nc) || 0 : null, duy_tri: median(ds.map((a) => a._tuoi)), nhan_rong: ds.length,
      khac_biet_usp: hiem === null ? null : Math.round(hiem * 100), gia_offer: (coGia ? 50 : 0) + 25 * Math.min(2, loaiUD.size),
      canh_tranh: -((banTheoSub.get(a0._sub) || 1) - 1) } };
});
const duDieuKien = sanPham.filter((p) => p.so_ad >= W.so_ad_toi_thieu);
const PR = {}; for (const c of ['nhu_cau', 'duy_tri', 'nhan_rong', 'canh_tranh']) PR[c] = pctRank(duDieuKien.map((p) => p._raw[c]));
const TIEU_CHI = [['nhu_cau', 'Tín hiệu nhu cầu thị trường', 'Nhu cầu'], ['duy_tri', 'Thời gian duy trì quảng cáo', 'Duy trì'],
  ['nhan_rong', 'Mức độ nhân rộng quảng cáo', 'Nhân rộng'], ['khac_biet_usp', 'Khả năng khác biệt hoá USP', 'USP'],
  ['gia_offer', 'Tiềm năng giá và Offer', 'Giá/Offer'], ['canh_tranh', 'Cơ hội từ mức độ cạnh tranh', 'Cạnh tranh']];
const hang = (s) => (s >= W.nguong.uu_tien ? 'Ưu tiên test' : s >= W.nguong.tiem_nang ? 'Tiềm năng test' : s >= W.nguong.theo_doi ? 'Theo dõi' : 'Chưa ưu tiên');
for (const p of duDieuKien) {
  const d = {};
  for (const [c] of TIEU_CHI) d[c] = PR[c] ? PR[c](p._raw[c]) : (p._raw[c] === null ? null : p._raw[c]);
  let tong = 0, w = 0, kq = 0;
  for (const [c] of TIEU_CHI) if (d[c] !== null) { tong += d[c] * (W.trong_so[c] || 0); w += W.trong_so[c] || 0; kq++; }
  p.diem = w ? Math.round((tong / w) * 10) / 10 : null; p.diem_thanh_phan = d; p.so_tieu_chi = kq; p.xep_hang = p.diem === null ? '' : hang(p.diem);
}
const winScore = duDieuKien.filter((p) => p.diem !== null).sort((x, y) => y.diem - x.diem || y.so_ad - x.so_ad);

// ===== 04 COMPETITOR =====
const pages = new Map();
for (const a of giu) { if (!pages.has(a.page_id)) pages.set(a.page_id, []); pages.get(a.page_id).push(a); }
const doiThu = [...pages.entries()].map(([id, ds]) => ({
  page_id: id, page_name: ds[0].page_name, so_ad: ds.length, sov: pct(ds.length, N),
  thuong_hieu: top1(ds, (a) => a.thuong_hieu), nganh: [...new Set(ds.map((a) => a._ng))].join(', '),
  sub_chinh: dem(ds, (a) => a._subL).slice(0, 2).map((x) => x[0]).join(', '),
  tuoi_trung_vi: median(ds.map((a) => a._tuoi)), tuoi_max: Math.max(0, ...ds.map((a) => a._tuoi || 0)),
  ad_moi_30_ngay: ds.filter(moi30).length,
  hook_chinh: lbl(SPEC.loai_hook, top1(ds, (a) => a.loai_hook)), angle_chinh: top1(ds, (a) => a._ang),
  dinh_dang: lbl(MEDIA, top1(ds, (a) => a.media)), ty_le_co_gia: pct(ds.filter((a) => so(a.gia)).length, ds.length),
  ad_chay_tu: ds.reduce((m, a) => (!m || (a.start_date || '9') < m ? a.start_date : m), ''),
  link: 'https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=KH&view_all_page_id=' + id,
})).sort((x, y) => y.so_ad - x.so_ad || (y.tuoi_max - x.tuoi_max));
const sovTheoCat = dem(giu, (a) => a._catL).map(([c, n]) => {
  const ds = giu.filter((a) => a._catL === c);
  return { category: c, so_ad: n, so_page: new Set(ds.map((a) => a.page_id)).size,
    top_page: dem(ds, (a) => a.page_name).slice(0, 3).map(([p, m]) => p + ' (' + pct(m, n) + '%)').join(' · ') };
});

// ===== 05 CUSTOMER =====
const nhuCau = dem(ph, (a) => tags(a.nhu_cau)).map(([t, n]) => {
  const ds = ph.filter((a) => tags(a.nhu_cau).includes(t));
  return { nhu_cau: lbl(SPEC.nhu_cau, t), ma: t, so_ad: n, ty_le: pct(n, NP), so_page: new Set(ds.map((a) => a.page_id)).size,
    tuoi_trung_vi: median(ds.map((a) => a._tuoi)), category_chinh: top1(ds, (a) => a._catL),
    pain_point: [...new Set(ds.slice().sort((x, y) => (y._tuoi || 0) - (x._tuoi || 0)).map((a) => a.pain_point).filter(Boolean))].slice(0, 3).join(' · ') };
}).sort((x, y) => (x.ma === 'khac') - (y.ma === 'khac') || y.so_ad - x.so_ad);
const doiTuong = dem(ph, (a) => tags(a.doi_tuong)).map(([t, n]) => {
  const ds = ph.filter((a) => tags(a.doi_tuong).includes(t));
  return { doi_tuong: lbl(SPEC.doi_tuong, t), so_ad: n, ty_le: pct(n, NP),
    nhu_cau_chinh: dem(ds, (a) => tags(a.nhu_cau).filter((x) => x !== 'khac')).slice(0, 3).map(([x]) => lbl(SPEC.nhu_cau, x)).join(', ') };
});
const catDs = dem(ph, (a) => a._catL).slice(0, 8).map((x) => x[0]);
const nhuCauXCat = { cot: catDs, dong: nhuCau.filter((r) => r.ma !== 'khac').slice(0, 10).map((r) => ({ nhu_cau: r.nhu_cau,
  so: catDs.map((c) => ph.filter((a) => a._catL === c && tags(a.nhu_cau).includes(r.ma)).length) })) };

// ===== 06 CREATIVE ("duy tri" = tuoi ad tai ngay moc, khong phai thoi gian chay quan sat duoc) =====
const nhomCreative = (arr, f, dict) => dem(arr, f).map(([c, n]) => {
  const ds = arr.filter((a) => [].concat(f(a)).includes(c));
  return { ten: lbl(dict, c) || c, so_ad: n, ty_le: pct(n, arr.length), tuoi_trung_vi: median(ds.map((a) => a._tuoi)),
    ty_le_tren_30_ngay: pct(ds.filter((a) => (a._tuoi || 0) >= 30).length, ds.length),
    vi_du: ds.slice().sort((x, y) => (y._tuoi || 0) - (x._tuoi || 0)).map((a) => a.hook).filter(Boolean).slice(0, 2).join(' · ') };
});
const creative = {
  hook: nhomCreative(ph, (a) => a.loai_hook || '', SPEC.loai_hook),
  angle: nhomCreative(ph, (a) => a._ang || '', {}),
  dinh_dang: nhomCreative(giu, (a) => a.media || '', MEDIA),
  cach_trien_khai: nhomCreative(giu, (a) => a.content_label || 'khac', CACH),
  hook_chay_lau: ph.filter((a) => a.hook).sort((x, y) => (y._tuoi || 0) - (x._tuoi || 0)).slice(0, 12).map((a) => ({
    hook: a.hook, loai_hook: lbl(SPEC.loai_hook, a.loai_hook), angle: a._ang, dinh_dang: lbl(MEDIA, a.media),
    so_ngay: a._tuoi, page_name: a.page_name, subcategory: a._subL, category: a._catL, link: a.ad_url })),
};

// ===== 07 PRICING & OFFER =====
const BIN = [[0, 10, '< $10'], [10, 20, '$10–20'], [20, 35, '$20–35'], [35, 60, '$35–60'], [60, 1e12, '≥ $60']];
const coUSD = ph.filter((a) => a._usd !== null), coKHR = ph.filter((a) => a.tien_te === 'KHR' && so(a.gia));
const giaTheoSub = dem(coUSD, (a) => a._subL).map(([s, n]) => {
  const g = coUSD.filter((a) => a._subL === s).map((a) => a._usd);
  return { subcategory: s, category: coUSD.find((a) => a._subL === s)._catL, so_ad_co_gia: n, gia_thap: Math.min(...g), gia_trung_vi: median(g), gia_cao: Math.max(...g),
    phan_khuc: (BIN.find((b) => median(g) >= b[0] && median(g) < b[1]) || [])[2] || '' };
});
const giam = ph.map((a) => (so(a.gia) && so(a.gia_goc) && a.gia_goc > a.gia ? (1 - a.gia / a.gia_goc) * 100 : null)).filter((x) => x !== null);
const gia = {
  so_ad_phan_tich: NP, so_ad_co_gia: ph.filter((a) => so(a.gia)).length, so_usd: coUSD.length, so_khr: coKHR.length,
  khr_trung_vi: median(coKHR.map((a) => so(a.gia))),
  phan_khuc: BIN.map(([lo, hi, t]) => ({ phan_khuc: t, so_ad: coUSD.filter((a) => a._usd >= lo && a._usd < hi).length })),
  theo_sub: giaTheoSub, giam_gia_trung_vi: median(giam.map((x) => Math.round(x))), so_ad_co_gia_goc: giam.length,
  uu_dai: dem(ph, (a) => tags(a.uu_dai)).map(([t, n]) => ({ uu_dai: lbl(SPEC.uu_dai, t), ma: t, so_ad: n, ty_le: pct(n, NP),
    tuoi_trung_vi: median(ph.filter((a) => tags(a.uu_dai).includes(t)).map((a) => a._tuoi)) })),
};

// ===== 08 KEY WIN & OPPORTUNITY =====
const voiDem = (ds, f, dict) => { const r = dem(ds, f)[0]; return r ? (dict ? lbl(dict, r[0]) : r[0]) + ' (' + r[1] + '/' + ds.length + ' ad)' : 'N/A'; };
const keyWin = winScore.slice(0, 3).map((p) => {
  const ds = p.ads;
  const g = ds.map((a) => a._usd).filter((x) => x !== null);
  const ud = dem(ds, (a) => tags(a.uu_dai).filter((t) => t !== 'khong_co')).slice(0, 2).map(([t]) => lbl(SPEC.uu_dai, t));
  const f = {
    product: p.ten_san_pham + ' – ' + p.subcategory + (p.nhu_cau_chinh ? ' · nhu cầu: ' + p.nhu_cau_chinh : ''),
    audience: voiDem(ds, (a) => tags(a.doi_tuong), SPEC.doi_tuong) + (top1(ds, (a) => a.pain_point) ? ' · pain point: "' + top1(ds, (a) => a.pain_point) + '"' : ''),
    usp: (top1(ds, (a) => a.usp) ? '"' + top1(ds, (a) => a.usp) + '" · ' : '') + voiDem(ds, (a) => tags(a.loai_usp), SPEC.loai_usp),
    angle: voiDem(ds, (a) => a._ang, {}),
    creative: 'Hook ' + voiDem(ds, (a) => a.loai_hook, SPEC.loai_hook) + ' · ' + voiDem(ds, (a) => a.media, MEDIA)
      + (top1(ds, (a) => a.hook) ? ' · ví dụ: "' + top1(ds, (a) => a.hook) + '"' : ''),
    offer: (g.length ? 'giá ~$' + median(g) + ' (n=' + g.length + ')' : 'không công bố giá') + (ud.length ? ' · ' + ud.join(', ') : ' · không ưu đãi'),
  };
  return { ten_san_pham: p.ten_san_pham, subcategory: p.subcategory, category: p.category, page_name: p.page_name, diem: p.diem, xep_hang: p.xep_hang,
    so_ad: p.so_ad, tuoi_trung_vi: p.tuoi_trung_vi, cong_thuc: f,
    gia_thuyet: 'Test ' + p.subcategory.toLowerCase() + (p.nhu_cau_chinh ? ' giải quyết "' + p.nhu_cau_chinh.toLowerCase() + '"' : '')
      + ' cho ' + (lbl(SPEC.doi_tuong, top1(ds, (a) => tags(a.doi_tuong))) || 'khách hàng').toLowerCase()
      + ', nhấn ' + (lbl(SPEC.loai_usp, top1(ds, (a) => tags(a.loai_usp).filter((t) => t !== 'khong_co'))) || 'công dụng').toLowerCase()
      + ', góc ' + (top1(ds, (a) => a._ang) || '—').toLowerCase()
      + ', mở bằng hook ' + (lbl(SPEC.loai_hook, top1(ds, (a) => a.loai_hook)) || '—').toLowerCase()
      + ' trên ' + (lbl(MEDIA, top1(ds, (a) => a.media)) || '—').toLowerCase()
      + (ud.length ? ', kèm ' + ud.join(', ').toLowerCase() : '') + '.' };
});
// Co hoi: subcategory co ad duy tri lau nhung it nguoi ban
const subTk = dem(ph, (a) => a._sub).filter(([, n]) => n >= 3).map(([s, n]) => {
  const ds = ph.filter((a) => a._sub === s);
  return { subcategory: SPEC.sub[s].nhan, category: SPEC.cat[SPEC.sub[s].cat].nhan, so_ad: n, nguoi_ban: banTheoSub.get(s) || 0,
    tuoi_trung_vi: median(ds.map((a) => a._tuoi)), nhu_cau_chinh: lbl(SPEC.nhu_cau, top1(ds, (a) => tags(a.nhu_cau).filter((t) => t !== 'khac'))) };
});
const prT = pctRank(subTk.map((r) => r.tuoi_trung_vi)), prB = pctRank(subTk.map((r) => -r.nguoi_ban));
const coHoi = subTk.map((r) => ({ ...r, diem_co_hoi: Math.round(((prT(r.tuoi_trung_vi) || 0) + (prB(-r.nguoi_ban) || 0)) / 2) }))
  .sort((x, y) => y.diem_co_hoi - x.diem_co_hoi).slice(0, 10);

// ===== Bang chi tiet (giu tu ban cu) =====
const ngayMoiNhat = giu.reduce((m, a) => ((a.ngay_phat_hien || '') > m ? a.ngay_phat_hien : m), '');
const ngayHienThi = giu.some((a) => a.ngay_phat_hien === homNay) ? homNay : ngayMoiNhat;
const adMoi = giu.filter((a) => a.ngay_phat_hien === ngayHienThi).sort((x, y) => String(y.start_date).localeCompare(String(x.start_date)))
  .map((a) => ({ page_name: a.page_name, category: a._catL, subcategory: a._subL, thong_diep: a.thong_diep_chinh,
    caption: tat(a.noi_dung, 140), bat_dau: a.start_date, co_o_KH: a.co_o_KH, link: a.ad_url }));
const chayLau = giu.filter((a) => a.dang_chay === 'true' && a._tuoi).sort((x, y) => y._tuoi - x._tuoi).slice(0, 25)
  .map((a) => ({ page_name: a.page_name, category: a._catL, subcategory: a._subL, so_ngay: a._tuoi, bat_dau: a.start_date,
    thay_lan_cuoi: a.lan_cuoi_thay, thong_diep: a.thong_diep_chinh, link: a.ad_url }));
// Tuong tac (like/share bai viet) da NGUNG thu thap tu 26/11 (crawl qua lau) -> khong dua len dashboard / Sheet.

// ===== 01 EXECUTIVE OVERVIEW: cau nhan dinh sinh tu so lieu (khong do AI viet) =====
const catTop = cay.flatMap((n) => n.category).filter((c) => c.ma !== '_').sort((x, y) => y.so_ad - x.so_ad);
const insight = [];
if (catTop[0]) insight.push(`Category nhiều quảng cáo nhất: ${catTop[0].category} (${catTop[0].so_ad} ad, ${catTop[0].ty_le}%), tiếp theo ${catTop.slice(1, 3).map((c) => c.category + ' ' + c.ty_le + '%').join(', ')}.`);
const tang = xuHuong.filter((r) => r.tin_hieu === 'Tăng tỷ trọng');
if (tang.length) insight.push(`Tỷ trọng trong ad mới 30 ngày tăng ở: ${tang.slice(0, 3).map((r) => r.category + ' (' + r.ad_moi_30_ngay + ' ad mới từ ' + r.page_ad_moi + ' Page)').join(', ')}.`);
if (nhuCau[0]) insight.push(`Nhu cầu được nhắm nhiều nhất: ${nhuCau.filter((r) => r.ma !== 'khac').slice(0, 3).map((r) => r.nhu_cau + ' (' + r.ty_le + '%)').join(', ')}.`);
if (doiThu[0]) insight.push(`Đối thủ hoạt động mạnh nhất: ${doiThu.slice(0, 3).map((p) => p.page_name + ' (' + p.so_ad + ' ad)').join(', ')}.`);
if (creative.hook[0]) insight.push(`Hook phổ biến nhất: ${creative.hook[0].ten} (${creative.hook[0].ty_le}%); định dạng ${creative.dinh_dang.map((r) => r.ten + ' ' + r.ty_le + '%').join(', ')}.`);
if (gia.so_usd) insight.push(`${gia.so_ad_co_gia}/${NP} ad công bố giá; giá USD phổ biến nhất ở phân khúc ${gia.phan_khuc.slice().sort((x, y) => y.so_ad - x.so_ad)[0].phan_khuc}.`);
if (winScore[0]) insight.push(`Sản phẩm điểm Win cao nhất: ${winScore[0].ten_san_pham} (${winScore[0].subcategory}) – ${winScore[0].diem}/100, ${winScore[0].xep_hang}.`);

return {
  hom_nay: homNay, cap_nhat_luc: k.cap_nhat_luc, ngay_moc: ngayMoc,
  kpi: { ad_trong_kho: all.length, ad_my_pham_tpcn: N, page: pages.size, dang_chay: giu.filter((a) => a.dang_chay === 'true').length,
    ad_moi: adMoi.length, ngay_ad_moi: ngayHienThi, chay_tren_30_ngay: giu.filter((a) => (a._tuoi || 0) >= 30).length,
    ty_le_khuyen_mai: pct(giu.filter((a) => a.co_khuyen_mai === true || a.co_khuyen_mai === 'true').length, N),
    nhom_nhieu_nhat: catTop[0] ? catTop[0].category + ' (' + catTop[0].so_ad + ' ad)' : '—',
    so_ad_moi_luot_nay: k.so_ad_moi_luot_nay, so_ad_thay_lai: k.so_ad_thay_lai,
    da_phan_tich: NP, co_gia: gia.so_ad_co_gia, thuong_hieu: new Set(ph.map((a) => normTen(a.thuong_hieu)).filter(Boolean)).size,
    san_pham_cham_diem: winScore.length, ad_moi_30_ngay: nMoi,
    lech_nganh: giu.filter((a) => a.nganh_lech).length, ngoai_danh_muc: giu.filter((a) => a.phan_tich_loi).length },
  nganh: cay.filter((n) => n.so_ad).map((n) => ({ nganh: n.nganh, so_ad: n.so_ad, ty_le: n.ty_le })), insight,
  xu_huong: { thang, theo_category: xuHuong }, cay: cay.filter((n) => n.so_ad),
  win_score: { trong_so: W.trong_so, tieu_chi: TIEU_CHI, so_ad_toi_thieu: W.so_ad_toi_thieu, nguong: W.nguong,
    so_san_pham: sanPham.length, san_pham: winScore.map(({ ads, _raw, key, ...p }) => p) },
  doi_thu: doiThu, sov_theo_category: sovTheoCat,
  nhu_cau: nhuCau, doi_tuong: doiTuong, nhu_cau_x_category: nhuCauXCat,
  creative, gia, key_win: keyWin, co_hoi: coHoi,
  ad_moi: adMoi, chay_lau: chayLau,
  ads_giu: giu.map((a) => ({ ad_library_id: a.ad_library_id, page_name: a.page_name, nganh: a._ng, category: a._catL, subcategory: a._subL,
    ten_san_pham: a.ten_san_pham || '', thuong_hieu: a.thuong_hieu || '',
    nhu_cau: tags(a.nhu_cau).map((t) => lbl(SPEC.nhu_cau, t)).join(', '), doi_tuong: tags(a.doi_tuong).map((t) => lbl(SPEC.doi_tuong, t)).join(', '),
    pain_point: a.pain_point || '', usp: a.usp || '', loai_usp: tags(a.loai_usp).map((t) => lbl(SPEC.loai_usp, t)).join(', '),
    angle: a._ang, hook: a.hook || '', loai_hook: lbl(SPEC.loai_hook, a.loai_hook), dinh_dang: lbl(MEDIA, a.media),
    gia: a.gia ?? '', gia_goc: a.gia_goc ?? '', tien_te: a.tien_te || '', uu_dai: tags(a.uu_dai).map((t) => lbl(SPEC.uu_dai, t)).join(', '),
    thong_diep: a.thong_diep_chinh, cach_trien_khai: CACH[a.content_label] || a.content_label,
    bat_dau: a.start_date, so_ngay_chay: a._tuoi, dang_chay: a.dang_chay === 'true' ? 'có' : 'không',
    phat_hien: a.ngay_phat_hien, thay_lan_cuoi: a.lan_cuoi_thay, co_o_KH: a.co_o_KH,
    caption: a.noi_dung, link: a.ad_url, nguon: a.nguon })),
};
}
const VIEW = { tat_ca: 'Tất cả', ...NG };
const views = {};
for (const v of Object.keys(VIEW)) {
  const r = tinh(v === 'tat_ca' ? giu : giu.filter((a) => a._ngMa === v));
  if (v !== 'tat_ca') delete r.ads_giu;   // bang chi tiet tung ad chi can 1 ban (Google Sheet)
  views[v] = r;
}
// Du lieu cho "Kham pha 360°" (dashboard tu drill-down Nganh -> Category -> Subcategory -> San pham -> Ad, chay trong trinh duyet).
// San pham = thuong hieu + subcategory (khong co thuong hieu: Page + subcategory), giong Win Score. Gia tri thieu = '' (hien N/A).
const nhan = (dict, v) => tags(v).map((t) => lbl(dict, t));
const du_lieu_360 = giu.map((a) => ({
  id: String(a.ad_library_id), page: a.page_name || '', ng: a._ng || '', cat: a._catL, sub: a._subL,
  sp: (normTen(a.thuong_hieu) ? 'b:' + normTen(a.thuong_hieu) : 'p:' + a.page_id) + '|' + (a._sub || '_'),
  ten: a.ten_san_pham || '', th: a.thuong_hieu || '',
  nc: nhan(SPEC.nhu_cau, a.nhu_cau), dt: nhan(SPEC.doi_tuong, a.doi_tuong), lu: nhan(SPEC.loai_usp, a.loai_usp), ud: nhan(SPEC.uu_dai, a.uu_dai),
  usp: a.usp || '', pp: a.pain_point || '', ang: a._ang, lh: lbl(SPEC.loai_hook, a.loai_hook), hook: a.hook || '',
  fmt: lbl(MEDIA, a.media), ct: CACH[a.content_label] || '', gia: so(a.gia), gg: so(a.gia_goc), tt: a.tien_te || '',
  tuoi: a._tuoi, bd: String(a.start_date || '').slice(0, 10), td: a.thong_diep_chinh || '', url: a.ad_url || '', pid: String(a.page_id || ''),
  pt: a._sub ? 1 : 0,   // da phan tich sau bang AI
  a3: a.angle_v31 || '', a3s: a.angle_v31_trang_thai || '',   // angle theo codebook v3.1 (dong thuan 2 model; ghi chu tham khao)
  // nhan phu (co mat, tru nhan chinh) + cau trich bang chung, de bang ad hien du nhieu nhan
  aco: String(a.angle_v31_co_mat || '').split(';').filter((m) => m && SPEC.angle[m] && SPEC.angle[m] !== a.angle_v31).map((m) => SPEC.angle[m]),
  abc: (() => { try { const b = JSON.parse(a.angle_bang_chung || '{}'); return Object.keys(b).filter((m) => SPEC.angle[m])
    .map((m) => SPEC.angle[m] + ': “' + String(b[m]).replace(/\s+/g, ' ').slice(0, 90) + '”').join(' | '); } catch (e) { return ''; } })(),
}));
// Cau hinh cho dashboard trong trinh duyet (Win Score tinh lai o client theo cung cong thuc)
const cfg360 = { ngay_moc: ngayMoc, hom_nay: homNay, cap_nhat_luc: k.cap_nhat_luc, win: W, so_ad_kho: all.length,
  lech_nganh: giu.filter((a) => a.nganh_lech).length };
return [{ json: { ...views.tat_ca, view_ten: VIEW, views, du_lieu_360, cfg360 } }];
