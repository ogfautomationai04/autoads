// Dung trang tick chon tu de xuat moi nhat. O tick san = danh sach dang dung (keyword_chon.json).
// Nhan o tick: "tu khoa — nghia tieng Viet · diem · ad phu hop/tong"; khi luu, lay phan truoc " — " / " · ".
const SEP = ' · ';
const dx = $('Đề xuất (JSON)').first().json || {};
let dangDung = ($('Lựa chọn hiện tại (JSON)').first().json.tu_khoa || []).map(String);
const dich = { ...Object.fromEntries((dx.tu_moi || []).filter((r) => r.nghia).map((r) => [r.keyword, r.nghia])), ...($json.dich || {}) };
// n8n tach gia tri tick san theo dau phay -> bo dau phay trong nhan
const sach = (x) => String(x).replace(/,/g, ' /');
const ten = (k) => sach(k) + (dich[k] && dich[k].toLowerCase() !== String(k).toLowerCase() ? ' — ' + sach(dich[k]) : '');
const deXuat = dx.de_xuat || [];
if (!dangDung.length) dangDung = dx.mac_dinh || [];
const nhan = (r) => ten(r.keyword) + SEP + r.diem + ' điểm' + SEP + r.so_phu_hop + '/' + r.so_ad + ' ad phù hợp' +
  (r.chua_du_du_lieu ? SEP + 'chưa đủ dữ liệu' : '');
// tu dang dung nhung khong con trong de xuat -> van hien de nguoi bo hoac giu
const ngoai = dangDung.filter((k) => !deXuat.some((r) => r.keyword === k));
const opts = [...deXuat.map(nhan), ...ngoai.map((k) => ten(k) + SEP + 'đang dùng, không có trong đề xuất')];
const tick = [...deXuat.filter((r) => dangDung.includes(r.keyword)).map(nhan), ...ngoai.map((k) => ten(k) + SEP + 'đang dùng, không có trong đề xuất')];
const sp = (dx.san_pham || []).map((r) => ten(r.keyword) + SEP + r.so_phu_hop + '/' + r.so_ad + ' ad phù hợp');
const fields = [
  { fieldLabel: 'Từ khoá cho lượt sau', fieldType: 'checkbox', fieldOptions: { values: opts.map((o) => ({ option: o })) },
    defaultValue: tick },   // mang nhan -> template n8n tick san (helper includes nhan mang hoac chuoi cach bang dau phay)
];
if (sp.length) fields.push({ fieldLabel: 'Thêm tên sản phẩm / thương hiệu (tốn phí SearchAPI, chưa thử trên Meta)', fieldType: 'checkbox',
  fieldOptions: { values: sp.map((o) => ({ option: o })) } });
const moi = (dx.tu_moi || []).map((r) => ten(r.keyword) + SEP + 'có trong ' + r.so_phu_hop + '/' + r.so_ad + ' ad phù hợp' + SEP + r.so_trang + ' Page');
if (moi.length) fields.push({ fieldLabel: 'Từ khoá chung mới (máy tìm trong nội dung ad / chưa thử trên Meta / tốn phí SearchAPI)', fieldType: 'checkbox',
  fieldOptions: { values: moi.map((o) => ({ option: o })) } });
fields.push({ fieldLabel: 'Thêm từ khác (mỗi dòng 1 từ)', fieldType: 'textarea', requiredField: false });
const luc = dx.luc ? new Date(dx.luc).toLocaleString('vi-VN', { timeZone: 'Asia/Phnom_Penh' }) : 'chưa có';
return [{ json: {
  tieu_de: 'Chọn từ khoá cho lượt quét sau',
  mo_ta: 'Đề xuất tính lúc ' + luc + ' từ kho ' + (dx.so_ad_kho || 0) + ' ad. Ô đã tick = danh sách đang dùng (' + dangDung.length +
    ' từ). Điểm = 50% tỷ lệ ad phù hợp + 30% số ad phù hợp + 20% ad mới 60 ngày. Tối đa 30 từ.',
  fields } }];
