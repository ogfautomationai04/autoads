// Chuyen ket qua Tong hop thanh cac tab Google Sheet theo 8 dashboard (ghi de toan bo moi luot).
const t = $('Tổng hợp').first().json;
const cfg = $('Cấu hình').first().json;
const S = (v) => (v === null || v === undefined ? '' : String(v));
const toRows = (arr, cols) => [cols.map((c) => c[0])].concat(arr.map((r) => cols.map((c) => S(typeof c[1] === 'function' ? c[1](r) : r[c[1]]))));
const k = t.kpi, ws = t.win_score;
const tabs = {
  '01_tong_quan': [['Chỉ số', 'Giá trị'], ['Cập nhật', t.hom_nay], ['Dữ liệu ad đang chạy tới', t.ngay_moc],
    ['Ad mỹ phẩm / TPCN', S(k.ad_my_pham_tpcn)], ['Ad tiếng Khmer trong kho', S(k.ad_trong_kho)], ['Page', S(k.page)],
    ['Thương hiệu nhận diện được', S(k.thuong_hieu)], ['Ad mới 30 ngày', S(k.ad_moi_30_ngay)], ['Chạy ≥ 30 ngày', S(k.chay_tren_30_ngay)],
    ['Đã phân tích sâu bằng AI', S(k.da_phan_tich)], ['Ad công bố giá', S(k.co_gia)], ['Sản phẩm chấm Win Score', S(k.san_pham_cham_diem)]]
    .concat(t.nganh.map((n) => ['Ngành ' + n.nganh, n.so_ad + ' ad (' + n.ty_le + '%)']))
    .concat([[''], ['Nhận định chính (sinh tự động từ số liệu)']]).concat(t.insight.map((s) => [s]))
    .concat([[''], ['Ghi chú', 'Số ad quan sát được trên Meta Ad Library, không phải doanh số. Phân loại do AI, chưa có người duyệt.']]),
  '02_xu_huong': toRows(t.xu_huong.theo_category, [['Category', 'category'], ['Ngành', 'nganh'], ['Số ad', 'so_ad'], ['Ad mới 30 ngày', 'ad_moi_30_ngay'], ['Số Page có ad mới', 'page_ad_moi'],
    ['% trong ad mới', 'ty_trong_ad_moi'], ['% trong ad cũ', 'ty_trong_ad_cu'], ['Tín hiệu', 'tin_hieu'],
    ...t.xu_huong.thang.map((m, i) => ['Bắt đầu ' + m, (r) => r.theo_thang[i]])])
    .concat([[''], ['Lưu ý: ảnh chụp ad đang chạy; chỉ so tỷ trọng giữa category, không phải tăng/giảm tuyệt đối.']]),
  '03_danh_muc': [['Ngành', 'Category', 'Subcategory', 'Số ad', 'Tỷ lệ %', 'Số Page', 'Tuổi ad trung vị (ngày)']]
    .concat(t.cay.flatMap((n) => n.category.flatMap((c) => c.sub.map((s) => [n.nganh, c.category, s.subcategory, S(s.so_ad), S(s.ty_le), S(s.page), S(s.tuoi_trung_vi)])))),
  '03_win_score': toRows(ws.san_pham, [['Sản phẩm', 'ten_san_pham'], ['Thương hiệu', 'thuong_hieu'], ['Page', 'page_name'], ['Subcategory', 'subcategory'],
    ['Category', 'category'], ['Điểm', 'diem'], ['Xếp hạng', 'xep_hang'], ['Số tiêu chí có dữ liệu', 'so_tieu_chi'],
    ...ws.tieu_chi.map(([c, ten]) => [ten + ' (' + (ws.trong_so[c] || 0) + '%)', (r) => r.diem_thanh_phan[c]]),
    ['Số ad', 'so_ad'], ['Số Page', 'so_page'], ['Tuổi ad trung vị', 'tuoi_trung_vi'], ['Nhu cầu chính', 'nhu_cau_chinh'],
    ['Loại USP chính', 'loai_usp_chinh']]),
  '04_doi_thu': toRows(t.doi_thu, [['Page', 'page_name'], ['Thương hiệu', 'thuong_hieu'], ['Số ad', 'so_ad'], ['Share of voice %', 'sov'],
    ['Ad mới 30 ngày', 'ad_moi_30_ngay'], ['Tuổi ad trung vị', 'tuoi_trung_vi'], ['Tuổi ad dài nhất', 'tuoi_max'], ['Subcategory chính', 'sub_chinh'],
    ['Hook chính', 'hook_chinh'], ['Angle chính', 'angle_chinh'], ['Định dạng', 'dinh_dang'], ['% ad có giá', 'ty_le_co_gia'],
    ['Ad chạy từ', 'ad_chay_tu'], ['Link Ad Library', 'link']]),
  '05_khach_hang': toRows(t.nhu_cau, [['Nhu cầu', 'nhu_cau'], ['Số ad', 'so_ad'], ['Tỷ lệ %', 'ty_le'], ['Số Page', 'so_page'],
    ['Tuổi ad trung vị', 'tuoi_trung_vi'], ['Category chính', 'category_chinh'], ['Pain point tiêu biểu', 'pain_point']])
    .concat([[''], ['Đối tượng', 'Số ad', 'Tỷ lệ %', 'Nhu cầu nhắm nhiều nhất']]).concat(t.doi_tuong.map((r) => [r.doi_tuong, S(r.so_ad), S(r.ty_le), r.nhu_cau_chinh])),
  '06_creative': [['Nhóm', 'Giá trị', 'Số ad', 'Tỷ lệ %', 'Tuổi ad trung vị', '% chạy ≥ 30 ngày', 'Ví dụ hook']]
    .concat([['Hook', t.creative.hook], ['Angle', t.creative.angle], ['Định dạng', t.creative.dinh_dang], ['Cách triển khai', t.creative.cach_trien_khai]]
      .flatMap(([n, rows]) => rows.map((r) => [n, r.ten, S(r.so_ad), S(r.ty_le), S(r.tuoi_trung_vi), S(r.ty_le_tren_30_ngay), r.vi_du || ''])))
    .concat([[''], ['Hook của ad duy trì lâu nhất', 'Loại', 'Angle', 'Định dạng', 'Số ngày', 'Page', 'Link']])
    .concat(t.creative.hook_chay_lau.map((r) => [r.hook, r.loai_hook, r.angle, r.dinh_dang, S(r.so_ngay), r.page_name, r.link])),
  '07_gia_uu_dai': toRows(t.gia.theo_sub, [['Subcategory', 'subcategory'], ['Số ad có giá USD', 'so_ad_co_gia'], ['Thấp nhất $', 'gia_thap'],
    ['Trung vị $', 'gia_trung_vi'], ['Cao nhất $', 'gia_cao'], ['Phân khúc', 'phan_khuc']])
    .concat([[''], ['Phân khúc (USD)', 'Số ad']]).concat(t.gia.phan_khuc.map((r) => [r.phan_khuc, S(r.so_ad)]))
    .concat([[''], ['Ưu đãi', 'Số ad', 'Tỷ lệ %', 'Tuổi ad trung vị']]).concat(t.gia.uu_dai.map((r) => [r.uu_dai, S(r.so_ad), S(r.ty_le), S(r.tuoi_trung_vi)]))
    .concat([[''], ['Ad có giá: ' + t.gia.so_ad_co_gia + '/' + t.gia.so_ad_phan_tich + ' (USD ' + t.gia.so_usd + ', riel ' + t.gia.so_khr + '; riel không quy đổi)']]),
  '08_key_win': [['Hạng', 'Sản phẩm', 'Subcategory', 'Điểm', 'Winning Product', 'Winning Audience', 'Winning USP', 'Winning Angle', 'Winning Creative', 'Winning Offer', 'Giả thuyết (chưa kiểm chứng)']]
    .concat(t.key_win.map((w, i) => [S(i + 1), w.ten_san_pham, w.subcategory, S(w.diem), w.cong_thuc.product, w.cong_thuc.audience, w.cong_thuc.usp,
      w.cong_thuc.angle, w.cong_thuc.creative, w.cong_thuc.offer, w.gia_thuyet]))
    .concat([[''], ['Cơ hội', 'Category', 'Số ad', 'Thương hiệu / Page bán', 'Tuổi ad trung vị', 'Nhu cầu chính', 'Điểm cơ hội']])
    .concat(t.co_hoi.map((r) => [r.subcategory, r.category, S(r.so_ad), S(r.nguoi_ban), S(r.tuoi_trung_vi), r.nhu_cau_chinh, S(r.diem_co_hoi)])),
  ads: toRows(t.ads_giu, [['Ad ID', 'ad_library_id'], ['Page', 'page_name'], ['Ngành', 'nganh'], ['Category', 'category'], ['Subcategory', 'subcategory'],
    ['Sản phẩm', 'ten_san_pham'], ['Thương hiệu', 'thuong_hieu'], ['Nhu cầu', 'nhu_cau'], ['Đối tượng', 'doi_tuong'], ['Pain point', 'pain_point'],
    ['USP', 'usp'], ['Loại USP', 'loai_usp'], ['Angle', 'angle'], ['Hook', 'hook'], ['Loại hook', 'loai_hook'], ['Định dạng', 'dinh_dang'],
    ['Giá', 'gia'], ['Giá gốc', 'gia_goc'], ['Tiền tệ', 'tien_te'], ['Ưu đãi', 'uu_dai'], ['Thông điệp chính', 'thong_diep'],
    ['Cách triển khai', 'cach_trien_khai'], ['Bắt đầu', 'bat_dau'], ['Số ngày chạy', 'so_ngay_chay'], ['Đang chạy', 'dang_chay'],
    ['Phát hiện', 'phat_hien'], ['Thấy lần cuối', 'thay_lan_cuoi'],
    ['Caption (gốc)', 'caption'], ['Link', 'link'], ['Nguồn', 'nguon']]),
};
const names = Object.keys(tabs);
const co = new Set(((($input.first().json.sheets) || [])).map((s) => s.properties && s.properties.title));
return [{ json: {
  sheet_id: cfg.google_sheet_id,
  tab_thieu: names.filter((n) => !co.has(n)).map((n) => ({ addSheet: { properties: { title: n } } })),
  clear: { ranges: names.map((n) => n + '!A:AZ') },
  update: { valueInputOption: 'RAW', data: names.map((n) => ({ range: n + '!A1', values: tabs[n] })) },
} }];
