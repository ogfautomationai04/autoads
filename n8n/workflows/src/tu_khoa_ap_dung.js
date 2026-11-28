// Doc lua chon tu trang tick -> danh sach tu khoa cho luot sau.
const SEP = ' · ';
const j = $input.first().json || {};
const dx = $('Đề xuất (JSON)').first().json || {};
const lay = (v) => (Array.isArray(v) ? v : v ? [v] : []).map((s) => String(s).split(SEP)[0].split(' — ')[0].trim()).filter(Boolean);
const chon = lay(j['Từ khoá cho lượt sau']);
const sp = lay(j['Thêm tên sản phẩm / thương hiệu (tốn phí SearchAPI, chưa thử trên Meta)']);
const moi = lay(j['Từ khoá chung mới (máy tìm trong nội dung ad / chưa thử trên Meta / tốn phí SearchAPI)']);
const them =String(j['Thêm từ khác (mỗi dòng 1 từ)'] || '').split(/\r?\n|,/).map((s) => s.trim()).filter(Boolean);
let tu_khoa = [...new Set([...chon, ...moi, ...sp, ...them])].slice(0, 30);
let nguon = 'nguoi_chon';
if (!tu_khoa.length) { tu_khoa = dx.mac_dinh || []; nguon = 'may_top20_khong_tick'; }
const nguoi = String($('Mở form chọn từ khoá').first().json['Người chọn'] || '').trim();
return [{ json: { tu_khoa, nguon, nguoi_chon: nguoi, luc: new Date().toISOString(), so_tu_khoa: tu_khoa.length,
  tu_ngoai_de_xuat: tu_khoa.filter((k) => !(dx.de_xuat || []).some((r) => r.keyword === k)),
  bo_so_voi_may: (dx.mac_dinh || []).filter((k) => !tu_khoa.includes(k)) } }];
