// DASHBOARD 360° - chay trong trinh duyet (nhung vao file HTML luc build). Du lieu: window.D360 (tung ad), window.CFG360.
// Cay ben trai = PHAM VI CHUNG cho ca 8 dashboard: Toan thi truong -> Nganh -> Category -> Subcategory -> San pham.
// Moi ten / so / thanh / o deu bam duoc: di xuong cap duoi, hoac mo danh sach ad cau thanh.
(function () {
  'use strict';
  var app = document.getElementById('app');
  if (!app) return;
  var D = window.D360 || [], CFG = window.CFG360 || {};
  var W = CFG.win || { trong_so: { nhu_cau: 20, duy_tri: 25, nhan_rong: 20, khac_biet_usp: 15, gia_offer: 10, canh_tranh: 10 }, so_ad_toi_thieu: 2, nguong: { uu_tien: 75, tiem_nang: 60, theo_doi: 45 } };
  var NA = 'N/A', CHUA = 'Chưa phân tích', KHONG_UD = 'Không có ưu đãi', KHONG_USP = 'Không nêu USP';
  var HIER = ['ng', 'cat', 'sub', 'sp'];
  var HNAME = { ng: 'Ngành', cat: 'Category', sub: 'Subcategory', sp: 'Sản phẩm' };
  var DIM = { ng: 'Ngành', cat: 'Category', sub: 'Subcategory', sp: 'Sản phẩm', page: 'Page', nc: 'Nhu cầu', dt: 'Đối tượng', lu: 'Loại USP',
    ang: 'Angle', lh: 'Loại hook', fmt: 'Định dạng', ct: 'Cách triển khai', ud: 'Ưu đãi', gb: 'Vùng giá', ab: 'Tuổi ad' };
  var MULTI = { nc: 1, dt: 1, lu: 1, ud: 1 };
  var LOC = ['nc', 'dt', 'ang', 'lh', 'fmt', 'ud', 'gb', 'ab'];
  var TABS = [['s1', '01', 'Executive Overview', 'Bức tranh tổng quan thị trường'], ['s2', '02', 'Market Trend', 'Nhóm nào tăng, giảm tỷ trọng quảng cáo?'],
    ['s3', '03', 'Product Intelligence', 'Sản phẩm nào có tín hiệu tốt?'], ['s4', '04', 'Competitor Intelligence', 'Đối thủ nào hoạt động mạnh?'],
    ['s5', '05', 'Customer Intelligence', 'Khách hàng đang được tiếp cận bằng nhu cầu nào?'], ['s6', '06', 'Creative Intelligence', 'Hook, Angle, Format nào được dùng nhiều và duy trì lâu?'],
    ['s7', '07', 'Pricing & Offer', 'Phân khúc giá và chiến thuật bán hàng'], ['s8', '08', 'Key Win & Opportunity', 'Nên ưu tiên nghiên cứu và test sản phẩm nào?'],
    ['cheo', '⊞', 'Phân tích chéo', 'Hai chiều bất kỳ, bấm ô để xem ad'], ['ads', '≡', 'Dữ liệu Ads', 'Danh sách quảng cáo cấu thành']];
  var st = { path: [], tab: 's1', loc: {}, q: '', ct: null, row: 'nc', col: 'ang', mo: {} };
  try { var luu = JSON.parse(localStorage.getItem('dash360') || 'null'); if (luu && luu.path) st.path = luu.path; } catch (e) {}

  // ---------- tien ich ----------
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function num(n) { return n == null || n === '' || isNaN(n) ? NA : Number(n).toLocaleString('vi-VN'); }
  function pctN(a, b) { return b ? Math.round(a * 1000 / b) / 10 : null; }
  function pct(a, b) { var p = pctN(a, b); return p == null ? NA : p.toLocaleString('vi-VN') + '%'; }
  function med(xs) { var a = xs.filter(function (x) { return typeof x === 'number' && !isNaN(x); }).sort(function (p, q) { return p - q; }); if (!a.length) return null; var m = a.length >> 1; return a.length % 2 ? a[m] : Math.round((a[m - 1] + a[m]) * 5) / 10; }
  function ngay(s) { var d = Date.parse(String(s || '').slice(0, 10) + 'T00:00:00Z'); return isNaN(d) ? null : d; }
  function vn(s) { return /^\d{4}-\d{2}-\d{2}/.test(s || '') ? s.slice(8, 10) + '/' + s.slice(5, 7) + '/' + s.slice(0, 4) : NA; }
  var MOC = ngay(CFG.ngay_moc) || Date.now();
  function moi30(r) { var s = ngay(r.bd); return s != null && (MOC - s) / 864e5 <= 30; }
  var THANG = []; (function () { var d = new Date(MOC); for (var i = 5; i >= 0; i--) THANG.push(new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() - i, 1)).toISOString().slice(0, 7)); })();
  function giaBand(r) { if (r.gia == null || r.gia === '') return 'Không công bố giá'; if (r.tt !== 'USD') return 'Giá riel (không quy đổi)'; var g = r.gia; return g < 10 ? '< $10' : g < 20 ? '$10–20' : g < 35 ? '$20–35' : g < 60 ? '$35–60' : '≥ $60'; }
  var GB_ORDER = ['< $10', '$10–20', '$20–35', '$35–60', '≥ $60', 'Giá riel (không quy đổi)', 'Không công bố giá'];
  function tuoiBand(r) { var d = r.tuoi; if (d == null) return NA; return d < 8 ? '0–7 ngày' : d < 15 ? '8–14 ngày' : d < 30 ? '15–29 ngày' : d < 60 ? '30–59 ngày' : d < 90 ? '60–89 ngày' : d < 180 ? '90–179 ngày' : '180+ ngày'; }
  function vals(r, k) {
    if (k === 'gb') return [giaBand(r)]; if (k === 'ab') return [tuoiBand(r)];
    if (MULTI[k]) return r[k] && r[k].length ? r[k] : [r.pt ? NA : CHUA];
    return [r[k] === '' || r[k] == null ? NA : r[k]];
  }
  function khop(r, k, v) { return vals(r, k).indexOf(v) >= 0; }
  function normTen(s) { return String(s || '').toLowerCase().normalize('NFKC').replace(/[^\p{L}\p{N}]+/gu, ''); }
  var TEN = {}; (function () { var m = {}; D.forEach(function (r) { var o = m[r.sp] = m[r.sp] || {}; var t = r.ten || r.th || r.page; o[t] = (o[t] || 0) + (r.ten ? 2 : 1); });
    Object.keys(m).forEach(function (k) { TEN[k] = Object.keys(m[k]).sort(function (a, b) { return m[k][b] - m[k][a]; })[0]; }); })();
  function hien(k, v) { return k === 'sp' ? (TEN[v] || v) : v; }
  function dem(rows, kieu) { var s = {}; rows.forEach(function (r) { var v = kieu === 'sp' ? r.sp : kieu === 'th' ? normTen(r.th) : kieu === 'page' ? r.page : r.id; if (v) s[v] = 1; }); return Object.keys(s).length; }
  function nhom(rows, k) {
    var m = {}; rows.forEach(function (r) { vals(r, k).forEach(function (v) { (m[v] = m[v] || []).push(r); }); });
    var ds = Object.keys(m).map(function (v) { return { ten: v, rows: m[v] }; });
    var cuoi = function (t) { return t === NA || t === CHUA || t === 'Khác' ? 1 : 0; };
    if (k === 'gb') return ds.sort(function (a, b) { return GB_ORDER.indexOf(a.ten) - GB_ORDER.indexOf(b.ten); });
    return ds.sort(function (a, b) { return cuoi(a.ten) - cuoi(b.ten) || b.rows.length - a.rows.length; });
  }
  function top1(rows, k, bo) { var g = nhom(rows, k).filter(function (x) { return x.ten !== NA && x.ten !== CHUA && (!bo || bo.indexOf(x.ten) < 0); })[0]; return g ? g.ten : ''; }
  function topChu(rows, k) { var m = {}; rows.forEach(function (r) { if (r[k]) m[r[k]] = (m[r[k]] || 0) + 1; }); return Object.keys(m).sort(function (a, b) { return m[b] - m[a]; })[0] || ''; }
  function pctRank(vs) { var a = vs.filter(function (v) { return v != null; }); return function (v) { if (v == null || !a.length) return null; var lt = 0, eq = 0; a.forEach(function (x) { if (x < v) lt++; else if (x === v) eq++; }); return Math.round(100 * (lt + 0.5 * eq) / a.length); }; }

  // ---------- nut bam (moi thanh phan deu la nut) ----------
  function nut(label, act, val, cls, tip) { return '<button type="button" class="' + (cls || 'lk') + '" data-x="' + act + '" data-v="' + esc(JSON.stringify(val)) + '"' + (tip ? ' title="' + esc(tip) + '"' : '') + '>' + label + '</button>'; }
  function diXuong(r) { return HIER.map(function (k) { return r[k]; }); }
  function xemNut(label, dk, tip) { return nut(label, 'xem', dk, 'lk', tip || 'Xem các ad cấu thành'); }
  // ten mot gia tri: chieu phan cap -> di xuong; chieu khac -> xem ad
  function tenNut(k, v, rows) {
    var i = HIER.indexOf(k);
    // gia tri phan cap (Nganh / Category / Subcategory / San pham): mo trang cua chinh no, du dang dung o dau
    if (i >= 0 && v !== NA && v !== CHUA && rows && rows[0]) return nut(esc(hien(k, v)) + ' ›', 'di', diXuong(rows[0]).slice(0, i + 1), 'lk', 'Mở trang ' + HNAME[k] + ': ' + hien(k, v));
    if (i === st.path.length && v !== NA && v !== CHUA) return nut(esc(hien(k, v)) + ' ›', 'di', st.path.concat([v]), 'lk', 'Đi xuống: ' + hien(k, v));
    return xemNut(esc(hien(k, v)), [{ k: k, v: v }]);
  }
  // o bang cua 1 ad / 1 san pham: gia tri cua cot k la nut
  function o(r, k) { return tenNut(k, r[k] === '' || r[k] == null ? NA : r[k], [r]); }
  function oDs(r, k) { return (r[k] || []).length ? r[k].map(function (v) { return xemNut(esc(v), [{ k: k, v: v }]); }).join(', ') : '<span class="muted">N/A</span>'; }
  function duongDan(r) { return o(r, 'ng') + ' <span class="muted">›</span> ' + o(r, 'cat') + ' <span class="muted">›</span> ' + o(r, 'sub'); }
  function card(title, body, note, cls) { return '<div class="card' + (cls ? ' ' + cls : '') + '">' + (title ? '<h3>' + title + '</h3>' : '') + body + (note ? '<p class="cov">' + note + '</p>' : '') + '</div>'; }
  function bang(cols, rows, trong, numFrom) {
    var nf = numFrom == null ? 1 : numFrom;
    return '<div class="tbl-wrap"><table><thead><tr>' + cols.map(function (c, i) { return '<th' + (i >= nf ? ' class="num"' : '') + '>' + esc(c) + '</th>'; }).join('') + '</tr></thead><tbody>' +
      (rows.length ? rows.map(function (r) { return '<tr>' + r.map(function (v, i) { return '<td' + (i >= nf ? ' class="num"' : '') + '>' + v + '</td>'; }).join('') + '</tr>'; }).join('')
        : '<tr><td colspan="' + cols.length + '" class="muted">' + esc(trong || 'Không có dữ liệu') + '</td></tr>') + '</tbody></table></div>';
  }
  // thanh ngang: moi dong bam duoc (ten -> di xuong/xem ad, so -> xem ad)
  function bars(rows, k, opt) {
    opt = opt || {}; var gs = nhom(rows, k).filter(function (g) { return !opt.bo || opt.bo.indexOf(g.ten) < 0; });
    if (opt.gioi) gs = gs.slice(0, opt.gioi);
    if (!gs.length) return '<p class="muted">Chưa có dữ liệu.</p>';
    var max = Math.max.apply(null, gs.map(function (g) { return g.rows.length; })), tong = opt.tong || rows.length;
    return '<div class="bars">' + gs.map(function (g) {
      return '<div class="bar-row"><div class="bar-label">' + tenNut(k, g.ten, g.rows) + '</div><div class="bar-track"><div class="bar" style="width:' + Math.max(1.5, 100 * g.rows.length / max).toFixed(1) + '%"></div></div>' +
        '<div class="bar-val">' + xemNut(num(g.rows.length), [{ k: k, v: g.ten }]) + ' <span class="muted">' + pct(g.rows.length, tong) + '</span></div></div>';
    }).join('') + '</div>';
  }
  function kpis(list) { return '<div class="kpis">' + list.map(function (x) { return '<div class="kpi">' + (x[3] ? nut('', 'xem', x[3], 'kpi-hit', 'Xem các ad cấu thành') : '') + '<div class="l">' + x[0] + '</div><div class="v">' + x[1] + '</div><div class="n">' + (x[2] || '') + '</div></div>'; }).join('') + '</div>'; }
  function mini(arr) { var m = Math.max.apply(null, [1].concat(arr)); return '<span class="mini" title="' + arr.join(' · ') + '">' + arr.map(function (v) { return '<i style="height:' + Math.max(2, 16 * v / m).toFixed(0) + 'px"></i>'; }).join('') + '</span>'; }
  function ring(v) { var r = 34, c = 2 * Math.PI * r, p = Math.max(0, Math.min(100, v || 0)) / 100; return '<svg class="ring" viewBox="0 0 84 84" role="img" aria-label="' + v + '/100"><circle cx="42" cy="42" r="34" class="ring-bg"/><circle cx="42" cy="42" r="34" class="ring-fg" stroke-dasharray="' + (c * p).toFixed(1) + ' ' + c.toFixed(1) + '" transform="rotate(-90 42 42)"/><text x="42" y="48" text-anchor="middle">' + Math.round(v || 0) + '</text></svg>'; }
  function badge(h) { return '<span class="badge b' + ({ 'Ưu tiên test': 3, 'Tiềm năng test': 2, 'Theo dõi': 1 }[h] || 0) + '">' + esc(h || '—') + '</span>'; }

  // ---------- Product Win Score: tinh 1 lan tren TOAN thi truong (diem khong doi khi di xuong) ----------
  var TIEU_CHI = [['nhu_cau', 'Tín hiệu nhu cầu thị trường', 'Nhu cầu'], ['duy_tri', 'Thời gian duy trì quảng cáo', 'Duy trì'], ['nhan_rong', 'Mức độ nhân rộng quảng cáo', 'Nhân rộng'],
    ['khac_biet_usp', 'Khả năng khác biệt hoá USP', 'USP'], ['gia_offer', 'Tiềm năng giá và Offer', 'Giá/Offer'], ['canh_tranh', 'Cơ hội từ mức độ cạnh tranh', 'Cạnh tranh']];
  var SP = {}, SPDS = [];
  (function () {
    var ph = D.filter(function (r) { return r.pt; }), g = {};
    ph.forEach(function (r) { (g[r.sp] = g[r.sp] || []).push(r); });
    var banSub = {}; Object.keys(g).forEach(function (k) { var s = g[k][0].sub; banSub[s] = (banSub[s] || 0) + 1; });
    var ncDem = {}; ph.forEach(function (r) { r.nc.forEach(function (t) { if (t !== 'Khác') ncDem[t] = (ncDem[t] || 0) + 1; }); });
    Object.keys(g).forEach(function (k) {
      var ds = g[k], a0 = ds[0];
      var nc = top1(ds, 'nc', ['Khác']), usp = top1(ds, 'lu', [KHONG_USP]);
      var khac = ph.filter(function (r) { return r.sub === a0.sub && r.sp !== k && r.lu.length; });
      var hiem = usp ? (khac.length ? 1 - khac.filter(function (r) { return r.lu.indexOf(usp) >= 0; }).length / khac.length : null) : 0;
      var loai = {}; ds.forEach(function (r) { r.ud.forEach(function (t) { if (t !== KHONG_UD) loai[t] = 1; }); });
      var coGia = ds.some(function (r) { return r.gia !== '' && r.gia != null; });
      SP[k] = { key: k, ads: ds, so_ad: ds.length, sub: a0.sub, cat: a0.cat, nc: nc, usp: usp,
        raw: { nhu_cau: nc ? ncDem[nc] || 0 : null, duy_tri: med(ds.map(function (r) { return r.tuoi; })), nhan_rong: ds.length,
          khac_biet_usp: hiem == null ? null : Math.round(hiem * 100), gia_offer: (coGia ? 50 : 0) + 25 * Math.min(2, Object.keys(loai).length), canh_tranh: -((banSub[a0.sub] || 1) - 1) } };
    });
    var du = Object.keys(SP).map(function (k) { return SP[k]; }).filter(function (p) { return p.so_ad >= W.so_ad_toi_thieu; });
    var PR = {}; ['nhu_cau', 'duy_tri', 'nhan_rong', 'canh_tranh'].forEach(function (c) { PR[c] = pctRank(du.map(function (p) { return p.raw[c]; })); });
    du.forEach(function (p) {
      var d = {}, tong = 0, w = 0, n = 0;
      TIEU_CHI.forEach(function (t) { var c = t[0]; d[c] = PR[c] ? PR[c](p.raw[c]) : p.raw[c]; if (d[c] != null) { tong += d[c] * (W.trong_so[c] || 0); w += W.trong_so[c] || 0; n++; } });
      p.tp = d; p.k = n; p.diem = w ? Math.round(tong / w * 10) / 10 : null;
      p.hang = p.diem == null ? '' : p.diem >= W.nguong.uu_tien ? 'Ưu tiên test' : p.diem >= W.nguong.tiem_nang ? 'Tiềm năng test' : p.diem >= W.nguong.theo_doi ? 'Theo dõi' : 'Chưa ưu tiên';
    });
    SPDS = du.filter(function (p) { return p.diem != null; }).sort(function (a, b) { return b.diem - a.diem || b.so_ad - a.so_ad; });
  })();
  function spTrongPV(rows) { var s = {}; rows.forEach(function (r) { s[r.sp] = 1; }); return SPDS.filter(function (p) { return s[p.key]; }); }

  // ---------- pham vi ----------
  function goc() {
    var q = st.q.toLowerCase();
    return D.filter(function (r) {
      for (var k in st.loc) if (st.loc[k] && !khop(r, k, st.loc[k])) return false;
      if (q && [r.id, r.page, r.ten, r.th, r.td, r.hook, r.usp, r.pp, r.sub, r.cat].join(' ').toLowerCase().indexOf(q) < 0) return false;
      return true;
    });
  }
  function pv() { return goc().filter(function (r) { return st.path.every(function (v, i) { return khop(r, HIER[i], v); }); }); }
  function capSau() { return HIER[st.path.length] || 'page'; }
  function tenPV() { return st.path.length ? hien(HIER[st.path.length - 1], st.path[st.path.length - 1]) : 'Toàn bộ thị trường'; }
  function laSP() { return st.path.length === HIER.length; }

  // ---------- 01 ----------
  function s1(rows) {
    var k = capSau(), n = rows.length, moi = rows.filter(moi30), lau = rows.filter(function (r) { return (r.tuoi || 0) >= 30; });
    var coGia = rows.filter(function (r) { return r.gia !== '' && r.gia != null; });
    var gs = nhom(rows, k).filter(function (g) { return g.ten !== NA && g.ten !== CHUA; });
    var ins = [];
    if (gs[0] && !laSP()) ins.push(HNAME[k] ? HNAME[k] + ' nhiều quảng cáo nhất: <b>' + esc(hien(k, gs[0].ten)) + '</b> (' + gs[0].rows.length + ' ad, ' + pct(gs[0].rows.length, n) + ')' + (gs[1] ? ', tiếp theo ' + gs.slice(1, 3).map(function (g) { return esc(hien(k, g.ten)) + ' ' + pct(g.rows.length, n); }).join(', ') : '') + '.' : 'Page nhiều ad nhất: <b>' + esc(gs[0].ten) + '</b> (' + gs[0].rows.length + ' ad).');
    var tg = xuHuong(rows).filter(function (r) { return r.tin_hieu === 'Tăng tỷ trọng'; });
    if (tg.length) ins.push('Tỷ trọng trong ad mới 30 ngày tăng ở: ' + tg.slice(0, 3).map(function (r) { return '<b>' + esc(hien(r.k, r.ten)) + '</b> (' + r.moi + ' ad mới từ ' + r.pmoi + ' Page)'; }).join(', ') + '.');
    var nc = nhom(rows.filter(function (r) { return r.pt; }), 'nc').filter(function (g) { return g.ten !== 'Khác' && g.ten !== NA; }).slice(0, 3);
    if (nc.length) ins.push('Nhu cầu được nhắm nhiều nhất: ' + nc.map(function (g) { return esc(g.ten) + ' (' + pct(g.rows.length, rows.filter(function (r) { return r.pt; }).length) + ')'; }).join(', ') + '.');
    var pg = nhom(rows, 'page').slice(0, 3); if (pg.length) ins.push('Đối thủ hoạt động mạnh nhất: ' + pg.map(function (g) { return esc(g.ten) + ' (' + g.rows.length + ' ad)'; }).join(', ') + '.');
    var hk = nhom(rows.filter(function (r) { return r.pt; }), 'lh').filter(function (g) { return g.ten !== NA; })[0];
    if (hk) ins.push('Hook phổ biến nhất: ' + esc(hk.ten) + ' (' + pct(hk.rows.length, rows.length) + '); định dạng ' + nhom(rows, 'fmt').map(function (g) { return esc(g.ten) + ' ' + pct(g.rows.length, n); }).join(', ') + '.');
    if (coGia.length) ins.push(coGia.length + '/' + n + ' ad công bố giá.');
    var w = spTrongPV(rows)[0]; if (w) ins.push('Sản phẩm điểm Win cao nhất: <b>' + esc(TEN[w.key]) + '</b> (' + esc(w.sub) + ') – ' + w.diem + '/100, ' + w.hang + '.');
    return kpis([['Quảng cáo', num(n), tenPV(), []], ['Sản phẩm', num(dem(rows, 'sp')), num(dem(rows, 'th')) + ' thương hiệu nhận diện được'], ['Page / đối thủ', num(dem(rows, 'page'))],
      ['Ad mới 30 ngày', num(moi.length), 'bắt đầu trong 30 ngày trước ' + vn(CFG.ngay_moc), null], ['Chạy ≥ 30 ngày', num(lau.length), pct(lau.length, n) + ' số ad'], ['Có công bố giá', pct(coGia.length, n), num(coGia.length) + ' ad']]) +
      '<div class="grid2">' + card('Nhận định chính', '<ul class="ins">' + (ins.map(function (s) { return '<li>' + s + '</li>'; }).join('') || '<li class="muted">Chưa đủ dữ liệu.</li>') + '</ul>', 'Câu nhận định sinh tự động từ số liệu của phạm vi đang chọn, không do AI viết.') +
      card(laSP() ? 'Page bán sản phẩm này' : 'Cơ cấu theo ' + HNAME[k], bars(rows, k), laSP() ? '' : 'Bấm tên để đi xuống ' + HNAME[k] + '; bấm số để xem ad.') + '</div>';
  }

  // ---------- 02 ----------
  function xuHuong(rows) {
    var k = capSau(), nMoi = rows.filter(moi30).length, nCu = rows.length - nMoi;
    return nhom(rows, k).map(function (g) {
      var m = g.rows.filter(moi30), cu = g.rows.length - m.length, tyM = pctN(m.length, nMoi) || 0, tyC = pctN(cu, nCu) || 0, r = tyC ? tyM / tyC : (m.length ? 9 : 1);
      var pm = {}; m.forEach(function (x) { pm[x.page] = 1; });
      return { k: k, ten: g.ten, rows: g.rows, moi: m.length, pmoi: Object.keys(pm).length, tyM: tyM, tyC: tyC,
        tin_hieu: m.length < 3 && cu < 3 ? 'Ít dữ liệu' : r >= 1.25 ? 'Tăng tỷ trọng' : r <= 0.8 ? 'Giảm tỷ trọng' : 'Ổn định',
        thang: THANG.map(function (t) { return g.rows.filter(function (x) { return String(x.bd).slice(0, 7) === t; }).length; }) };
    });
  }
  function s2(rows) {
    var k = capSau(), xh = xuHuong(rows);
    var sig = function (t) { return '<span class="sig ' + ({ 'Tăng tỷ trọng': 'su', 'Giảm tỷ trọng': 'sd' }[t] || 'sn') + '">' + ({ 'Tăng tỷ trọng': '▲ ', 'Giảm tỷ trọng': '▼ ' }[t] || '') + t + '</span>'; };
    return card('Tỷ trọng theo ' + (HNAME[k] || 'Page') + ': ad mới 30 ngày so với ad cũ hơn', bang([HNAME[k] || 'Page', 'Số ad', 'Ad mới 30 ngày', 'Số Page có ad mới', '% trong ad mới', '% trong ad cũ', 'Tín hiệu', 'Ad theo tháng bắt đầu (' + THANG[0].slice(5) + '/' + THANG[0].slice(2, 4) + ' → ' + THANG[5].slice(5) + '/' + THANG[5].slice(2, 4) + ')'],
      xh.map(function (r) { return [tenNut(k, r.ten, r.rows), xemNut(num(r.rows.length), [{ k: k, v: r.ten }]), num(r.moi), num(r.pmoi), (r.tyM + '').replace('.', ',') + '%', (r.tyC + '').replace('.', ',') + '%', sig(r.tin_hieu), mini(r.thang)]; })),
      '<b>Đọc đúng:</b> dữ liệu là ảnh chụp các ad <b>đang chạy</b> ngày ' + vn(CFG.ngay_moc) + '; ad đã dừng không có trong dữ liệu nên tháng gần luôn nhiều ad hơn. Vì vậy chỉ so <b>tỷ trọng</b> giữa các nhóm, không kết luận tăng/giảm tuyệt đối. Tín hiệu từ 1–2 Page là hoạt động của một nhà quảng cáo, chưa phải xu hướng. Xu hướng thật cần chạy hằng ngày 4–8 tuần.');
  }

  // ---------- 03 ----------
  function diemSP(p) {
    return '<div class="hero"><div><div class="hero-v">' + p.diem + '<span>/100</span></div><div class="hero-n">' + nut(esc(TEN[p.key]) + ' ›', 'di', diXuong(p.ads[0]), 'lk') + '</div><div class="muted">' + esc(p.sub) + ' · ' + esc(p.ads[0].page) + ' · ' + badge(p.hang) + '</div></div>' + ring(p.diem) + '</div>' +
      TIEU_CHI.map(function (t) { var v = p.tp[t[0]]; return '<div class="crit"><div class="crit-h"><span>' + t[1] + '</span><span class="muted">Trọng số ' + (W.trong_so[t[0]] || 0) + '% · <b>' + (v == null ? NA : v) + '</b></span></div><div class="bar-track"><div class="bar" style="width:' + (v || 0) + '%"></div></div></div>'; }).join('') +
      '<p class="cov">Dựa trên ' + p.k + '/6 tiêu chí, so với toàn thị trường. Trọng số chỉnh trong node Cấu hình (<code>win_score</code>); mô hình thử nghiệm, chưa hiệu chỉnh bằng kết quả bán hàng thật.</p>';
  }
  function hoSo(rows) {
    var id = st.path[st.path.length - 1], s = rows.filter(function (r) { return r.sp === id; });
    if (!s.length) return card('', '<p class="muted">Không có dữ liệu sản phẩm (kiểm tra bộ lọc).</p>');
    var r0 = s[0];
    function ds(k) { return nhom(s, k).filter(function (g) { return g.ten !== NA && g.ten !== CHUA; }).map(function (g) { return xemNut(esc(g.ten), [{ k: k, v: g.ten }]) + ' <span class="muted">(' + g.rows.length + ')</span>'; }).join(', ') || NA; }
    function chu(k) { var a = []; s.forEach(function (r) { if (r[k] && a.indexOf(r[k]) < 0) a.push(r[k]); }); return a.length ? a.slice(0, 3).map(function (x) { return '“' + esc(x) + '”'; }).join('<br>') : NA; }
    var u = s.filter(function (r) { return r.tt === 'USD'; }).map(function (r) { return r.gia; });
    var dong = [['Thương hiệu', esc(r0.th || NA)], ['Page', ds('page')], ['Nhu cầu', ds('nc')], ['Đối tượng', ds('dt')], ['Pain point', chu('pp')], ['USP', chu('usp')], ['Loại USP', ds('lu')],
      ['Angle', ds('ang')], ['Hook', chu('hook')], ['Loại hook', ds('lh')], ['Định dạng', ds('fmt')], ['Giá (USD, trung vị)', u.length ? '$' + med(u) + ' <span class="muted">(n=' + u.length + ')</span>' : NA], ['Ưu đãi', ds('ud')],
      ['Tuổi ad trung vị / dài nhất', num(med(s.map(function (r) { return r.tuoi; }))) + ' / ' + num(Math.max.apply(null, s.map(function (r) { return r.tuoi || 0; }))) + ' ngày']];
    var p = SP[id];
    return '<div class="grid2">' + card('Hồ sơ sản phẩm: ' + esc(TEN[id]), '<div style="margin:-6px 0 8px;font-size:13px">' + duongDan(r0) + '</div><div class="prof">' + dong.map(function (d) { return '<div class="pi"><span class="muted">' + d[0] + '</span><span>' + d[1] + '</span></div>'; }).join('') + '</div>') +
      card('Product Win Score', p && p.diem != null ? diemSP(p) : '<p class="muted">Sản phẩm có dưới ' + W.so_ad_toi_thieu + ' ad hoặc chưa phân tích nên không chấm điểm.</p>') + '</div>' + card('Các quảng cáo của sản phẩm (' + s.length + ')', bangAds(s));
  }
  function s3(rows) {
    if (laSP()) return hoSo(rows);
    var k = capSau(), sp = spTrongPV(rows);
    var ten = TIEU_CHI.map(function (t) { return t[2]; });
    return '<div class="grid2">' + card(HNAME[k] + ' trong ' + esc(tenPV()), bangNhom(rows, k, true), 'Bấm tên để đi xuống; bấm số Ads để xem ad.') +
      card('Product Win Score – sản phẩm điểm cao nhất trong phạm vi', sp[0] ? diemSP(sp[0]) : '<p class="muted">Chưa có sản phẩm đủ dữ liệu để chấm điểm.</p>') + '</div>' +
      card('Xếp hạng Product Win Score (' + sp.length + ' sản phẩm có ≥ ' + W.so_ad_toi_thieu + ' ad)', bang(['#', 'Sản phẩm', 'Subcategory', 'Điểm', 'Xếp hạng'].concat(ten).concat(['Số ad', 'Tuổi ad TV']),
        sp.slice(0, 60).map(function (p, i) {
          return [i + 1, nut('<b>' + esc(TEN[p.key]) + '</b> ›', 'di', diXuong(p.ads[0]), 'lk') + '<div class="muted">' + o(p.ads[0], 'page') + '</div>', o(p.ads[0], 'sub') + '<div class="muted">' + o(p.ads[0], 'cat') + '</div>', '<b>' + p.diem + '</b>', badge(p.hang)]
            .concat(TIEU_CHI.map(function (t) { return p.tp[t[0]] == null ? '<span class="muted">N/A</span>' : p.tp[t[0]]; }))
            .concat([xemNut(num(p.so_ad), [{ k: 'sp', v: p.key }]), num(p.raw.duy_tri)]);
        }), 'Chưa có sản phẩm đủ dữ liệu.', 3),
        '<details><summary>Cách tính từng tiêu chí</summary><ul><li><b>Nhu cầu</b>: số ad toàn thị trường nhắm cùng nhu cầu chính → xếp hạng phần trăm.</li><li><b>Duy trì</b>: tuổi trung vị các ad của sản phẩm → xếp hạng phần trăm.</li><li><b>Nhân rộng</b>: số ad → xếp hạng phần trăm.</li><li><b>USP</b>: độ hiếm của loại USP chính trong cùng subcategory so với sản phẩm khác; không có sản phẩm khác để so = N/A; không nêu USP = 0.</li><li><b>Giá/Offer</b>: có công bố giá = 50, mỗi loại ưu đãi = 25 (tối đa 2).</li><li><b>Cạnh tranh</b>: càng ít thương hiệu/Page khác bán cùng subcategory càng cao.</li><li>Sản phẩm = thương hiệu + subcategory (không có thương hiệu: Page + subcategory). Điểm tính so với toàn thị trường nên không đổi khi đi xuống.</li></ul></details>');
  }
  function bangNhom(rows, k, laCap, gioi) {
    var gs = nhom(rows, k), du = gioi && gs.length > gioi; if (du) gs = gs.slice(0, gioi);
    var max = Math.max.apply(null, [1].concat(gs.map(function (g) { return g.rows.length; })));
    return bang([DIM[k], 'Ads', 'SP', 'Brand', 'Page', 'Tỷ trọng', 'Tuổi ad TV'], gs.map(function (g) {
      return [tenNut(k, g.ten, g.rows), xemNut(num(g.rows.length), [{ k: k, v: g.ten }]), num(dem(g.rows, 'sp')), num(dem(g.rows, 'th')), num(dem(g.rows, 'page')),
        pct(g.rows.length, rows.length) + '<span class="xbar"><i style="width:' + (100 * g.rows.length / max).toFixed(0) + '%"></i></span>', num(med(g.rows.map(function (r) { return r.tuoi; })))];
    })) + (du ? '<p class="cov">Hiện ' + gioi + ' giá trị nhiều ad nhất.</p>' : '');
  }

  // ---------- 04 ----------
  function s4(rows) {
    var k = capSau(), n = rows.length, gs = nhom(rows, 'page');
    var link = function (r) { return r.pid ? '<a href="https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=KH&view_all_page_id=' + encodeURIComponent(r.pid) + '" target="_blank" rel="noopener noreferrer" title="Mở trên Ad Library">↗</a>' : ''; };
    var t1 = card('Đối thủ hoạt động mạnh trong ' + esc(tenPV()) + ' (' + gs.length + ' Page)', bang(['Page', 'Số ad', 'Share of voice', 'Ad mới 30 ngày', 'Tuổi ad TV / dài nhất', 'Subcategory chính', 'Hook chính', 'Angle chính', 'Định dạng', '% có giá'],
      gs.slice(0, 40).map(function (g) {
        var r0 = g.rows[0];
        return [xemNut(esc(g.ten), [{ k: 'page', v: g.ten }]) + ' ' + link(r0) + (top1(g.rows, 'sp') ? '<div class="muted">' + esc(TEN[top1(g.rows, 'sp')] || '') + '</div>' : ''),
          xemNut(num(g.rows.length), [{ k: 'page', v: g.ten }]), pct(g.rows.length, n), num(g.rows.filter(moi30).length),
          num(med(g.rows.map(function (r) { return r.tuoi; }))) + ' / ' + num(Math.max.apply(null, g.rows.map(function (r) { return r.tuoi || 0; }))) + ' ngày',
          nhom(g.rows, 'sub').slice(0, 2).map(function (x) { return tenNut('sub', x.ten, x.rows); }).join(', ')].concat(['lh', 'ang', 'fmt'].map(function (k) {
            var v = top1(g.rows, k); return v ? xemNut(esc(v), [{ k: 'page', v: g.ten }, { k: k, v: v }]) : '<span class="muted">N/A</span>'; })).concat([
          pct(g.rows.filter(function (r) { return r.gia !== '' && r.gia != null; }).length, g.rows.length)]);
      })), gs.length > 40 ? 'Hiện 40 Page nhiều ad nhất. Bấm tên Page để xem toàn bộ ad của Page.' : 'Bấm tên Page để xem toàn bộ ad của Page; ↗ mở Page trên Ad Library.');
    if (laSP()) return t1;
    return t1 + card('Ai dẫn đầu từng ' + HNAME[k], bang([HNAME[k], 'Số ad', 'Số Page', 'Top 3 Page (share of voice trong nhóm)'], nhom(rows, k).map(function (g) {
      return [tenNut(k, g.ten, g.rows), xemNut(num(g.rows.length), [{ k: k, v: g.ten }]), num(dem(g.rows, 'page')),
        nhom(g.rows, 'page').slice(0, 3).map(function (p) { return xemNut(esc(p.ten), [{ k: k, v: g.ten }, { k: 'page', v: p.ten }]) + ' <span class="muted">' + pct(p.rows.length, g.rows.length) + '</span>'; }).join(' · ')];
    })));
  }

  // ---------- 05 ----------
  function s5(rows) {
    var ph = rows.filter(function (r) { return r.pt; }), k = laSP() ? 'page' : capSau();
    var nc = nhom(ph, 'nc').filter(function (g) { return g.ten !== NA; }).slice(0, 10), cols = nhom(ph, k).slice(0, 8), max = 1;
    var o = nc.map(function (g) { return cols.map(function (c) { var v = g.rows.filter(function (r) { return khop(r, k, c.ten); }).length; if (v > max) max = v; return v; }); });
    var mx = nc.length ? '<div class="tbl-wrap"><table class="mx"><thead><tr><th>Nhu cầu \\ ' + (HNAME[k] || 'Page') + '</th>' + cols.map(function (c) { return '<th class="num">' + tenNut(k, c.ten, c.rows) + '</th>'; }).join('') + '</tr></thead><tbody>' +
      nc.map(function (g, i) { return '<tr><td>' + xemNut(esc(g.ten), [{ k: 'nc', v: g.ten }]) + '</td>' + cols.map(function (c, j) { var v = o[i][j]; return '<td class="num heat" style="--a:' + (v ? (0.08 + 0.72 * v / max).toFixed(2) : 0) + '">' + (v ? xemNut(String(v), [{ k: 'nc', v: g.ten }, { k: k, v: c.ten }]) : '<span class="muted">·</span>') + '</td>'; }).join('') + '</tr>'; }).join('') + '</tbody></table></div>' : '<p class="muted">Chưa có dữ liệu.</p>';
    var pain = nc.map(function (g) {
      var a = []; g.rows.slice().sort(function (x, y) { return (y.tuoi || 0) - (x.tuoi || 0); }).forEach(function (r) { if (r.pp && a.indexOf(r.pp) < 0) a.push(r.pp); });
      return [xemNut(esc(g.ten), [{ k: 'nc', v: g.ten }]), xemNut(num(g.rows.length), [{ k: 'nc', v: g.ten }]), num(dem(g.rows, 'page')), a.length ? a.slice(0, 3).map(esc).join(' · ') : '<span class="muted">N/A</span>'];
    });
    return (ph.length < rows.length ? '<p class="cov">Tính trên ' + ph.length + '/' + rows.length + ' ad đã phân tích sâu.</p>' : '') +
      '<div class="grid2">' + card('Nhu cầu khách hàng được nhắm tới', bars(ph, 'nc', { gioi: 12, bo: [NA] })) + card('Đối tượng khách hàng', bars(ph, 'dt', { bo: [NA] }) +
        bang(['Đối tượng', 'Nhu cầu nhắm nhiều nhất'], nhom(ph, 'dt').filter(function (g) { return g.ten !== NA; }).map(function (g) { return [xemNut(esc(g.ten), [{ k: 'dt', v: g.ten }]), nhom(g.rows, 'nc').filter(function (x) { return x.ten !== 'Khác' && x.ten !== NA; }).slice(0, 3).map(function (x) { return xemNut(esc(x.ten), [{ k: 'dt', v: g.ten }, { k: 'nc', v: x.ten }]); }).join(', ')]; }), '', 2)) + '</div>' +
      card('Nhu cầu × ' + (HNAME[k] || 'Page') + ' (số ad)', mx, 'Bấm ô để xem đúng các ad của tổ hợp; bấm tên cột để đi xuống.') +
      card('Pain point tiêu biểu theo nhu cầu', bang(['Nhu cầu', 'Số ad', 'Số Page', 'Pain point (từ ad chạy lâu nhất)'], pain, 'Chưa có dữ liệu.', 1));
  }

  // ---------- 06 ----------
  function bangCr(rows, k) {
    return bang([DIM[k], 'Số ad', '%', 'Tuổi ad trung vị', '% chạy ≥ 30 ngày'], nhom(rows, k).filter(function (g) { return g.ten !== CHUA; }).map(function (g) {
      return [xemNut(esc(g.ten), [{ k: k, v: g.ten }]), xemNut(num(g.rows.length), [{ k: k, v: g.ten }]), pct(g.rows.length, rows.length), num(med(g.rows.map(function (r) { return r.tuoi; }))) + ' ngày', pct(g.rows.filter(function (r) { return (r.tuoi || 0) >= 30; }).length, g.rows.length)];
    }));
  }
  function s6(rows) {
    var ph = rows.filter(function (r) { return r.pt; });
    var coA3 = ph.filter(function (r) { return (r.a3s === 'dong_thuan' || r.a3s === 'da_kiem_tu_dong'); }).length;
    var a3Card = card('Góc truyền thông theo codebook v3.1 (tham khảo)',
      bars(ph.filter(function (r) { return r.a3s === 'dong_thuan' || r.a3s === 'da_kiem_tu_dong'; }), 'a3', { bo: [NA], tong: coA3 }) +
      '<p class="cov"><b>Đọc đúng:</b> ' + coA3 + '/' + ph.length + ' quảng cáo có nhãn: hoặc hai model đồng ý, hoặc một model đã qua kiểm trích dẫn và danh mục. ' +
      'Chưa có người đối chiếu nên độ đúng chưa đo được. Chỉ dùng để tham khảo; không dùng để chốt Winning Angle.</p>');
    var lau = ph.filter(function (r) { return r.hook; }).sort(function (a, b) { return (b.tuoi || 0) - (a.tuoi || 0); }).slice(0, 12);
    return a3Card + '<div class="grid2">' + card('Loại hook', bars(ph, 'lh', { bo: [NA] }) + bangCr(ph, 'lh')) + '' + '</div>' +
      '<div class="grid2">' + card('Định dạng', bars(rows, 'fmt') + bangCr(rows, 'fmt')) + card('Cách triển khai nội dung', bangCr(rows, 'ct')) + '</div>' +
      card('Hook của các ad duy trì lâu nhất', bang(['Hook (dịch tiếng Việt)', 'Loại', 'Angle', 'Định dạng', 'Số ngày', 'Sản phẩm · Page', ''], lau.map(function (r) {
        return [esc(r.hook), xemNut(esc(r.lh || NA), [{ k: 'lh', v: r.lh || NA }]), xemNut(esc(r.ang || NA), [{ k: 'ang', v: r.ang || NA }]), o(r, 'fmt'), num(r.tuoi), o(r, 'sp') + '<div class="muted">' + o(r, 'page') + '</div>', adLink(r.url)];
      }), 'Chưa có dữ liệu.', 4), '"Duy trì" = tuổi của ad tới ngày ' + vn(CFG.ngay_moc) + ' (ad vẫn đang chạy), không phải tổng thời gian chạy đã quan sát. Chưa có chi tiêu / reach để biết ad nào hiệu quả.');
  }

  // ---------- 07 ----------
  function s7(rows) {
    var ph = rows.filter(function (r) { return r.pt; }), co = ph.filter(function (r) { return r.gia !== '' && r.gia != null; }), usd = co.filter(function (r) { return r.tt === 'USD'; }), khr = co.filter(function (r) { return r.tt === 'KHR'; });
    var giam = ph.map(function (r) { return r.gia && r.gg && r.gg > r.gia ? (1 - r.gia / r.gg) * 100 : null; }).filter(function (x) { return x != null; });
    var theoSub = nhom(usd, 'sub').map(function (g) { var a = g.rows.map(function (r) { return r.gia; }); return [tenNut('sub', g.ten, g.rows), xemNut(num(a.length), [{ k: 'sub', v: g.ten }]), '$' + Math.min.apply(null, a), '<b>$' + med(a) + '</b>', '$' + Math.max.apply(null, a), giaBand({ gia: med(a), tt: 'USD' })]; });
    var kud = nhom(ph, 'ud').filter(function (g) { return g.ten === KHONG_UD; })[0];
    return '<p class="cov">' + co.length + '/' + ph.length + ' ad đã phân tích có công bố giá (' + usd.length + ' ghi USD, ' + khr.length + ' ghi riel' + (khr.length ? ', trung vị ' + num(med(khr.map(function (r) { return r.gia; }))) + ' ៛' : '') + '). Giá riel không quy đổi; phân khúc chỉ tính trên ad ghi USD nên là mẫu nhỏ.</p>' +
      '<div class="grid2">' + card('Phân khúc giá', bars(ph, 'gb')) + card('Chiến thuật ưu đãi', bars(ph, 'ud', { bo: [KHONG_UD, NA] }), (kud ? kud.rows.length + ' ad không có ưu đãi. ' : '') + (giam.length ? 'Mức giảm giá trung vị ' + Math.round(med(giam)) + '% (' + giam.length + ' ad ghi cả giá gốc).' : '')) + '</div>' +
      card('Giá theo subcategory (USD)', bang(['Subcategory', 'Số ad có giá', 'Thấp nhất', 'Trung vị', 'Cao nhất', 'Phân khúc'], theoSub, 'Chưa có ad nào ghi giá USD trong phạm vi này.'));
  }

  // ---------- 08 ----------
  function s8(rows) {
    var sp = spTrongPV(rows).slice(0, 3);
    function voi(ds, k, bo) { var g = nhom(ds, k).filter(function (x) { return x.ten !== NA && x.ten !== CHUA && (!bo || bo.indexOf(x.ten) < 0); })[0]; return g ? xemNut(esc(g.ten), [{ k: 'sp', v: ds[0].sp }, { k: k, v: g.ten }]) + ' <span class="muted">(' + g.rows.length + '/' + ds.length + ' ad)</span>' : NA; }
    var PART = [['Winning Product', 'Sản phẩm và nhu cầu'], ['Winning Audience', 'Đối tượng và pain point'], ['Winning USP', 'Lợi điểm khác biệt'], ['Winning Angle', 'Góc truyền thông'], ['Winning Creative', 'Hook, định dạng'], ['Winning Offer', 'Giá, ưu đãi']];
    var the = sp.map(function (p, i) {
      var ds = p.ads, g = ds.filter(function (r) { return r.tt === 'USD'; }).map(function (r) { return r.gia; });
      var ud = nhom(ds, 'ud').filter(function (x) { return x.ten !== KHONG_UD && x.ten !== NA; }).slice(0, 2).map(function (x) { return x.ten; });
      var f = [esc(TEN[p.key]) + ' – ' + esc(p.sub) + (p.nc ? ' · nhu cầu: ' + esc(p.nc) : ''), voi(ds, 'dt') + (topChu(ds, 'pp') ? ' · pain point: “' + esc(topChu(ds, 'pp')) + '”' : ''),
        (topChu(ds, 'usp') ? '“' + esc(topChu(ds, 'usp')) + '” · ' : '') + voi(ds, 'lu', [KHONG_USP]), voi(ds, 'ang'), 'Hook ' + voi(ds, 'lh') + ' · ' + voi(ds, 'fmt') + (topChu(ds, 'hook') ? ' · ví dụ: “' + esc(topChu(ds, 'hook')) + '”' : ''),
        (g.length ? 'giá ~$' + med(g) + ' (n=' + g.length + ')' : 'không công bố giá') + (ud.length ? ' · ' + ud.map(esc).join(', ') : ' · không ưu đãi')];
      var gt = 'Test ' + p.sub.toLowerCase() + (p.nc ? ' giải quyết “' + p.nc.toLowerCase() + '”' : '') + ' cho ' + (top1(ds, 'dt') || 'khách hàng').toLowerCase() + ', nhấn ' + (p.usp || 'công dụng').toLowerCase() + ', góc ' + (top1(ds, 'ang') || '—').toLowerCase() +
        ', mở bằng hook ' + (top1(ds, 'lh') || '—').toLowerCase() + ' trên ' + (top1(ds, 'fmt') || '—').toLowerCase() + (ud.length ? ', kèm ' + ud.join(', ').toLowerCase() : '') + '.';
      return '<div class="card kw"><div class="kw-h"><div><div class="muted">Top ' + (i + 1) + ' · ' + o(ds[0], 'sub') + '</div><h3>' + nut(esc(TEN[p.key]) + ' ›', 'di', diXuong(ds[0]), 'lk') + '</h3><div class="muted">' + o(ds[0], 'page') + ' · ' + xemNut(ds.length + ' ad', [{ k: 'sp', v: p.key }]) + ' · tuổi trung vị ' + num(p.raw.duy_tri) + ' ngày · ' + badge(p.hang) + '</div></div>' + ring(p.diem) + '</div>' +
        PART.map(function (x, j) { return '<div class="kw-row"><div class="kw-l">' + x[0] + '<span>' + x[1] + '</span></div><div>' + f[j] + '</div></div>'; }).join('<div class="plus">+</div>') +
        '<div class="hyp"><b>= Winning Strategy Hypothesis</b><p>' + esc(gt) + '</p></div></div>';
    }).join('');
    var subs = nhom(rows.filter(function (r) { return r.pt; }), 'sub').filter(function (g) { return g.rows.length >= 3 && g.ten !== CHUA; }).map(function (g) {
      var ban = {}; g.rows.forEach(function (r) { ban[r.sp] = 1; });
      return { g: g, ban: Object.keys(ban).length, tuoi: med(g.rows.map(function (r) { return r.tuoi; })), nc: top1(g.rows, 'nc', ['Khác']) };
    });
    var pT = pctRank(subs.map(function (x) { return x.tuoi; })), pB = pctRank(subs.map(function (x) { return -x.ban; }));
    subs.forEach(function (x) { x.diem = Math.round(((pT(x.tuoi) || 0) + (pB(-x.ban) || 0)) / 2); });
    subs.sort(function (a, b) { return b.diem - a.diem; });
    return (the ? '<div class="kw-grid">' + the + '</div>' : card('', '<p class="muted">Chưa có sản phẩm đủ dữ liệu để chấm điểm trong phạm vi này.</p>')) +
      '<p class="cov">Mỗi yếu tố là giá trị xuất hiện nhiều nhất trong các ad của sản phẩm (kèm số ad). Đây là <b>giả thuyết để test, chưa kiểm chứng</b>: chưa có doanh số, chi tiêu hay tỷ lệ chuyển đổi.</p>' +
      (laSP() ? '' : card('Cơ hội: subcategory có ad duy trì lâu nhưng ít người bán', bang(['Subcategory', 'Số ad', 'Thương hiệu / Page bán', 'Tuổi ad trung vị', 'Nhu cầu chính', 'Điểm cơ hội'], subs.slice(0, 10).map(function (x) {
        return [nut(esc(x.g.ten) + ' ›', 'di', [x.g.rows[0].ng, x.g.rows[0].cat, x.g.ten], 'lk') + '<div class="muted">' + o(x.g.rows[0], 'cat') + '</div>', xemNut(num(x.g.rows.length), [{ k: 'sub', v: x.g.ten }]), num(x.ban), num(x.tuoi) + ' ngày', esc(x.nc || NA), '<b>' + x.diem + '</b>'];
      }), 'Chưa đủ dữ liệu (cần subcategory có ≥ 3 ad).'), 'Điểm cơ hội = trung bình xếp hạng phần trăm của tuổi ad trung vị (cao = nhu cầu đã duy trì) và số người bán (thấp = ít cạnh tranh).'));
  }

  // ---------- phan tich cheo & danh sach ad ----------
  function cheo(rows) {
    var ks = Object.keys(DIM).filter(function (k) { return k !== 'sp'; });
    function chon(ten, key, cur, khac) { return '<label>' + ten + ' <select data-xc="' + key + '">' + ks.filter(function (k) { return k !== khac; }).map(function (k) { return '<option value="' + k + '"' + (k === cur ? ' selected' : '') + '>' + DIM[k] + '</option>'; }).join('') + '</select></label>'; }
    var rg = nhom(rows, st.row).slice(0, 25), cg = nhom(rows, st.col).slice(0, 12), max = 1;
    var o = rg.map(function (g) { return cg.map(function (c) { var n = g.rows.filter(function (r) { return khop(r, st.col, c.ten); }).length; if (n > max) max = n; return n; }); });
    return card('Phân tích chéo (số ad)', '<div class="ctl">' + chon('Dòng', 'row', st.row, st.col) + chon('Cột', 'col', st.col, st.row) + '</div><div class="tbl-wrap"><table class="mx"><thead><tr><th>' + DIM[st.row] + ' \\ ' + DIM[st.col] + '</th>' +
      cg.map(function (c) { return '<th class="num">' + esc(c.ten) + '</th>'; }).join('') + '<th class="num">Tổng</th></tr></thead><tbody>' +
      rg.map(function (g, i) { return '<tr><td>' + tenNut(st.row, g.ten, g.rows) + '</td>' + cg.map(function (c, j) { var n = o[i][j]; return '<td class="num heat" style="--a:' + (n ? (0.08 + 0.72 * n / max).toFixed(2) : 0) + '">' + (n ? xemNut(String(n), [{ k: st.row, v: g.ten }, { k: st.col, v: c.ten }]) : '<span class="muted">·</span>') + '</td>'; }).join('') + '<td class="num">' + xemNut(num(g.rows.length), [{ k: st.row, v: g.ten }]) + '</td></tr>'; }).join('') +
      '</tbody></table></div>', 'Bấm ô để xem đúng các ad của tổ hợp. Hiện tối đa 25 dòng × 12 cột nhiều ad nhất.');
  }
  function adLink(u) { return /^https?:\/\//.test(u || '') ? '<a href="' + esc(u) + '" target="_blank" rel="noopener noreferrer">Xem ad ↗</a>' : ''; }
  // Angle codebook v3.1: nhan chinh + nhan phu (nhieu nhan) + trang thai kiem; re chuot = cau trich bang chung
  function angCell(r) {
    var tt = r.a3s === 'can_xem_lai' ? ' <span class="muted" title="Trượt kiểm tự động">⚠ cần xem lại</span>' : r.a3s === 'dong_thuan' ? ' <span class="muted" title="2 model gán cùng nhãn chính">✓✓</span>' : r.a3s === 'da_kiem_tu_dong' ? ' <span class="muted" title="Qua kiểm tự động (trích dẫn có thật)">✓</span>' : '';
    var phu = (r.aco || []).length ? '<div class="muted">+ ' + r.aco.map(esc).join(', ') + '</div>' : '';
    return '<span' + (r.abc ? ' title="' + esc(r.abc) + '" style="cursor:help"' : '') + '>' + o(r, 'ang') + tt + '</span>' + phu + '<div class="muted">Hook: ' + o(r, 'lh') + '</div>';
  }
  function bangAds(rows) {
    var gh = 300, ds = rows.slice().sort(function (a, b) { return (b.tuoi || 0) - (a.tuoi || 0); });
    return bang(['Sản phẩm · Page', 'Subcategory · Category', 'Thông điệp / hook', 'Angle (chính + phụ) · Loại hook', 'Định dạng', 'Giá', 'Ưu đãi', 'Tuổi', ''], ds.slice(0, gh).map(function (r) {
      return [o(r, 'sp') + '<div class="muted">' + o(r, 'page') + '</div>', o(r, 'sub') + '<div class="muted">' + o(r, 'cat') + '</div>', '<div class="msg">' + esc(r.td || NA) + (r.hook ? '<div class="muted">Hook: ' + esc(r.hook) + '</div>' : '') + '</div>',
        angCell(r), o(r, 'fmt'), r.gia === '' || r.gia == null ? '<span class="muted">N/A</span>' : (r.tt === 'USD' ? '$' + num(r.gia) : num(r.gia) + ' ៛'),
        oDs(r, 'ud'), r.tuoi == null ? NA : num(r.tuoi) + ' ngày', adLink(r.url)];
    }), 'Không có quảng cáo.', 5) + (ds.length > gh ? '<p class="cov">Hiện ' + gh + '/' + ds.length + ' ad chạy lâu nhất. Lọc thêm hoặc xuất CSV để xem đủ.</p>' : '');
  }
  function locCt(rows) { var c = st.ct || []; return rows.filter(function (r) { return c.every(function (x) { return khop(r, x.k, x.v); }); }); }
  function dsAds(rows) {
    var c = st.ct || [], l = locCt(rows);
    return card('', '<div class="detail"><b>' + num(l.length) + ' quảng cáo</b> trong ' + esc(tenPV()) + (c.length ? ' · ' + c.map(function (x) { return esc(DIM[x.k] + ': ' + hien(x.k, x.v)); }).join(' · ') + ' ' + nut('× bỏ điều kiện', 'xem', null, 'btn') : '') + ' ' + nut('Sao chép CSV', 'csv', null, 'btn pri') + '</div>' + bangAds(l));
  }

  // ---------- ve ----------
  function cay(rows, d, path) {
    if (d >= HIER.length) return '';
    var k = HIER[d];
    return nhom(rows, k).map(function (g) {
      var p = path.concat([g.ten]), id = JSON.stringify(p), mo = st.mo[id], la = d === HIER.length - 1, on = JSON.stringify(st.path) === id;
      return '<div class="tr' + (on ? ' on' : '') + '" style="padding-left:' + (d * 12) + 'px">' + (la ? '<span class="dot">·</span>' : nut(mo ? '▾' : '▸', 'mo', p, 'tg')) +
        nut(esc(hien(k, g.ten)), 'di', p, 'tn', hien(k, g.ten)) + '<span class="tc">' + g.rows.length + '</span></div>' + (mo && !la ? cay(g.rows, d + 1, p) : '');
    }).join('');
  }
  var VE = { s1: s1, s2: s2, s3: s3, s4: s4, s5: s5, s6: s6, s7: s7, s8: s8, cheo: cheo, ads: dsAds };
  // Ca 10 phan nam lien nhau tren MOT trang; hang nut tren cung la muc luc (cuon toi phan do).
  function ve() {
    var g = goc(), rows = pv();
    // Luon ve duoc tong quan: nut Len mot cap + Toan thi truong + breadcrumb, ghim cung muc luc o dau trang
    var len = st.path.length ? nut('↑ Lên một cấp', 'di', st.path.slice(0, -1), 'crumb up', 'Về ' + (st.path.length > 1 ? hien(HIER[st.path.length - 2], st.path[st.path.length - 2]) : 'toàn bộ thị trường')) : '';
    var bc = len + nut('⌂ Toàn bộ thị trường', 'di', [], 'crumb' + (st.path.length ? '' : ' here')) + st.path.map(function (v, i) { return '<span class="muted">›</span>' + nut(esc(HNAME[HIER[i]] + ': ' + hien(HIER[i], v)), 'di', st.path.slice(0, i + 1), 'crumb' + (i === st.path.length - 1 ? ' here' : '')); }).join('');
    var soLoc = Object.keys(st.loc).filter(function (k) { return st.loc[k]; }).length + (st.q ? 1 : 0);
    var loc = '<details class="filters"' + (soLoc ? ' open' : '') + '><summary>Bộ lọc thuộc tính' + (soLoc ? ' (' + soLoc + ' đang bật)' : '') + '</summary><div class="frow">' + LOC.map(function (k) {
      return '<label>' + DIM[k] + ' <select data-xf="' + k + '"><option value="">Tất cả</option>' + nhom(D, k).map(function (x) { return '<option' + (st.loc[k] === x.ten ? ' selected' : '') + '>' + esc(x.ten) + '</option>'; }).join('') + '</select></label>';
    }).join('') + '<label class="q">Tìm <input data-xq value="' + esc(st.q) + '" placeholder="Sản phẩm, Page, hook, Ad ID…"></label>' + nut('Xoá lọc', 'xoa', null, 'btn') + '</div></details>';
    var muc = TABS.map(function (t) { return nut('<b>' + t[1] + '</b>' + t[2], 'tab', t[0], 'tab' + (st.tab === t[0] ? ' on' : '')); }).join('');
    var than = rows.length ? TABS.map(function (t) {
      return '<section class="blk" data-s="' + t[0] + '" id="sec-' + t[0] + '"><div class="sec-h"><span class="sec-n">' + t[1] + '</span><div><h2>' + esc(t[2]) + ' <span class="scope">· ' + esc(tenPV()) + '</span></h2><p class="q">' + esc(t[3]) + '</p></div></div>' + VE[t[0]](rows) + '</section>';
    }).join('') : card('', '<p class="muted">Không có quảng cáo nào khớp phạm vi và bộ lọc hiện tại.</p>');
    app.innerHTML = '<aside class="side"><div class="side-h">PHÂN CẤP THỊ TRƯỜNG</div>' + nut('⌂ Toàn bộ thị trường<span class="tc">' + g.length + '</span>', 'di', [], 'tn root' + (st.path.length ? '' : ' on')) + cay(g, 0, []) +
      '<p class="side-note">Chọn một nhánh: cả trang (01 → Dữ liệu Ads) tính lại cho phạm vi đó.</p></aside>' +
      '<div class="main"><div class="stick"><nav class="tabs">' + muc + '</nav><div class="crumbs">' + bc + '</div></div>' + loc + than + '</div>';
    try { localStorage.setItem('dash360', JSON.stringify({ path: st.path })); } catch (e) {}
  }
  // phan dang nam o dau man hinh (de giu nguyen cho dang xem khi ve lai)
  function caoGhim() { var g = app.querySelector('.stick'); return g ? g.offsetHeight : 0; }   // chieu cao thanh ghim khi da dinh o dinh man hinh
  function phanHienTai() {
    var cao = caoGhim() + 40, cur = 's1';
    app.querySelectorAll('.blk').forEach(function (b) { if (b.getBoundingClientRect().top <= cao) cur = b.getAttribute('data-s'); });
    return cur;
  }
  // cuon toi phan id, chua cho thanh ghim o tren
  function toi(id, mem) {
    var b = document.getElementById('sec-' + id); if (!b) return;
    var y = b.getBoundingClientRect().top + window.scrollY - caoGhim() - 6;
    window.scrollTo({ top: Math.max(0, y), behavior: mem ? 'smooth' : 'auto' });
    if (!mem) danhDau();
  }
  function danhDau() { var c = phanHienTai(); if (c === st.tab) return; st.tab = c; app.querySelectorAll('.tab').forEach(function (t) { t.classList.toggle('on', JSON.parse(t.getAttribute('data-v')) === c); }); }
  function csv(rows) {
    var cols = [['id', 'Ad ID'], ['ng', 'Ngành'], ['cat', 'Category'], ['sub', 'Subcategory'], ['ten', 'Sản phẩm'], ['th', 'Thương hiệu'], ['page', 'Page'], ['nc', 'Nhu cầu'], ['dt', 'Đối tượng'], ['pp', 'Pain point'],
      ['usp', 'USP'], ['lu', 'Loại USP'], ['ang', 'Angle'], ['lh', 'Loại hook'], ['hook', 'Hook'], ['fmt', 'Định dạng'], ['gia', 'Giá'], ['tt', 'Tiền tệ'], ['ud', 'Ưu đãi'], ['tuoi', 'Tuổi ad (ngày)'], ['bd', 'Bắt đầu'], ['td', 'Thông điệp'], ['url', 'Link']];
    function q(v) { var s = Array.isArray(v) ? v.join('|') : String(v == null ? '' : v); if (/^[=+\-@\t\r]/.test(s)) s = "'" + s; return '"' + s.replace(/"/g, '""') + '"'; }
    var t = [cols.map(function (c) { return q(c[1]); }).join(',')].concat(rows.map(function (r) { return cols.map(function (c) { return q(c[0] === 'ten' ? (TEN[r.sp] || r.ten) : r[c[0]]); }).join(','); })).join('\r\n');
    // Sao chep CSV vao clipboard (trinh xem artifact chan tai file); dan vao Google Sheet / Excel
    var nutCsv = app.querySelector('[data-x="csv"]');
    function bao(msg) { if (nutCsv) { nutCsv.textContent = msg; setTimeout(function () { if (nutCsv) nutCsv.textContent = 'Sao chép CSV'; }, 2500); } }
    function chon() { var ta = document.createElement('textarea'); ta.value = t; ta.style.cssText = 'width:100%;height:120px;margin-top:8px'; ta.readOnly = true; var d = app.querySelector('.detail'); if (d) d.after(ta); ta.select(); bao('Đã bôi đen, bấm Ctrl+C để chép'); }
    try { navigator.clipboard.writeText(t).then(function () { bao('Đã sao chép ' + rows.length + ' dòng'); }, chon); } catch (e) { chon(); }
  }

  // ---------- su kien ----------
  app.addEventListener('click', function (e) {
    var el = e.target.closest('[data-x]'); if (!el) return;
    var v = JSON.parse(el.getAttribute('data-v') || 'null'), a = el.getAttribute('data-x');
    var tu = el.closest('.blk'), phan = tu ? tu.getAttribute('data-s') : phanHienTai(), y = window.scrollY;
    if (a === 'tab') { st.tab = v; app.querySelectorAll('.tab').forEach(function (t) { t.classList.toggle('on', JSON.parse(t.getAttribute('data-v')) === v); }); toi(v, true); return; }
    if (a === 'csv') { csv(locCt(pv())); return; }
    if (a === 'mo') { var id = JSON.stringify(v); st.mo[id] = !st.mo[id]; ve(); window.scrollTo(0, y); return; }
    if (a === 'xoa') { st.loc = {}; st.q = ''; ve(); window.scrollTo(0, y); return; }
    if (a === 'xem') { st.ct = v; ve(); toi('ads'); return; }   // bam so / gia tri -> danh sach ad cau thanh
    if (a === 'di') {                                                 // doi pham vi: ca trang tinh lai, giu nguyen phan dang xem
      st.path = v; v.forEach(function (_, i) { st.mo[JSON.stringify(v.slice(0, i + 1))] = true; }); st.ct = null;
      ve(); toi(phan === 'ads' ? 's1' : phan); danhDau();
    }
  });
  app.addEventListener('change', function (e) {
    var el = e.target, y = window.scrollY;
    if (el.hasAttribute('data-xf')) st.loc[el.getAttribute('data-xf')] = el.value; else if (el.hasAttribute('data-xc')) st[el.getAttribute('data-xc')] = el.value; else return;
    ve(); window.scrollTo(0, y);
  });
  app.addEventListener('keydown', function (e) { if (e.key === 'Enter' && e.target.hasAttribute('data-xq')) { var y = window.scrollY; st.q = e.target.value; ve(); window.scrollTo(0, y); } });
  var hen = 0; window.addEventListener('scroll', function () { if (!hen) hen = requestAnimationFrame(function () { hen = 0; danhDau(); }); }, { passive: true });
  // duong dan luu lan truoc khong con hop le -> ve lai tu dau
  if (st.path.length && !pv().length) st.path = [];
  st.path.forEach(function (_, i) { st.mo[JSON.stringify(st.path.slice(0, i + 1))] = true; });
  ve();
})();
