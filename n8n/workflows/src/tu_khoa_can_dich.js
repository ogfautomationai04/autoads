// Tu dien dich tu khoa sang tieng Viet: co san + file tu_khoa/dich_tu_khoa.json (AI bo sung dan).
// Ra: dich (tu dien da gop), can_dich (tu co chu Khmer chua co ban dich -> gui DeepSeek), ai_body.
const CO_SAN = {
  'អាហារបំប៉ន': 'thực phẩm bổ sung / bổ dưỡng', 'ស្បែក': 'da', 'សម្រស់': 'sắc đẹp', 'ខូឡាជែន': 'collagen',
  'អរម៉ូនស្ត្រី': 'nội tiết tố nữ', 'កាល់ស្យូម': 'canxi', 'ក្រែមសំណើម': 'kem dưỡng ẩm', 'សុខភាពស្ត្រី': 'sức khoẻ phụ nữ',
  'ព្យាបាលមុន': 'trị mụn', 'សាប៊ូលាងសក់': 'xà phòng gội đầu', 'កាត់បន្ថយទម្ងន់': 'giảm cân', 'វីតាមីន': 'vitamin',
  'probiotic': 'men vi sinh', 'whitening': 'làm trắng da', 'serum': 'serum', 'skincare': 'chăm sóc da',
  'supplement': 'thực phẩm bổ sung', 'collagen': 'collagen', 'vitamin': 'vitamin',
};
let file = {};
try {
  const it = $input.first();
  if (it && it.binary && it.binary.data) {
    const x = JSON.parse((await this.helpers.getBinaryDataBuffer(0, 'data')).toString('utf8'));
    file = (Array.isArray(x) ? x[0] : x) || {};
  }
} catch (e) { file = {}; }
const dx = $('Đề xuất (JSON)').first().json || {};
// nghia cua tu moi do AI ghi kem luc tim -> khong can dich lai
const tuMoi = Object.fromEntries((dx.tu_moi || []).filter((r) => r.nghia).map((r) => [r.keyword, r.nghia]));
const dich = { ...tuMoi, ...CO_SAN, ...file };
const chon = $('Lựa chọn hiện tại (JSON)').first().json.tu_khoa || [];
const tat_ca = [...new Set([...(dx.de_xuat || []).map((r) => r.keyword), ...chon, ...(dx.san_pham || []).map((r) => r.keyword)])];
const KHMER = /[ក-៿]/;
const can_dich = tat_ca.filter((k) => KHMER.test(k) && !dich[k]).slice(0, 40);
const ai_body = {
  model: 'deepseek-v4.1-flash', temperature: 0,
  messages: [
    { role: 'system', content: 'Bạn dịch từ khoá tìm quảng cáo mỹ phẩm / thực phẩm chức năng tiếng Khmer sang tiếng Việt. ' +
      'Mỗi từ dịch ngắn gọn (tối đa 6 chữ), giữ nguyên tên thương hiệu. Chỉ trả về MỘT object JSON {"từ gốc": "nghĩa tiếng Việt"}, không giải thích.' },
    { role: 'user', content: JSON.stringify(can_dich) },
  ],
};
return [{ json: { dich, can_dich, so_can_dich: can_dich.length, ai_body } }];
