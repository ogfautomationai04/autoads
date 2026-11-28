// Tim tu khoa CHUNG moi: gui mau caption ad phu hop cho DeepSeek de goi y tu tim kiem chua dung.
// Vao: ket qua 'Chấm điểm từ khoá' ($input), kho (__KHO_NODE__), Cấu hình (ai_model).
// Ra: giu nguyen ket qua cham diem + ai_body. Buoc sau ('Kiểm từ khoá mới') dem bang chung trong kho.
const C = { SO_AD_MAU: 60, DO_DAI: 220 };
const cd = $input.first().json;
const cfg = $('Cấu hình').first().json;
const ads = $('__KHO_NODE__').first().json.ads || [];
const daDung = [...new Set([...(cd.de_xuat || []).map((r) => r.keyword), ...(cd.dang_dung || []),
  ...ads.flatMap((a) => String(a.tu_khoa || '').split('|').map((s) => s.trim()).filter(Boolean))])];
// lay mau trai deu theo subcategory (vong tron), uu tien ad moi
const rel = ads.filter((a) => a.ai_relevance === 'relevant' && String(a.noi_dung || '').trim())
  .sort((a, b) => String(b.start_date || '').localeCompare(String(a.start_date || '')));
const nhom = new Map();
for (const a of rel) { const k = a.sub_category || a.category || 'khac'; if (!nhom.has(k)) nhom.set(k, []); nhom.get(k).push(a); }
const mau = [];
for (let i = 0; mau.length < C.SO_AD_MAU; i++) {
  let them = false;
  for (const L of nhom.values()) if (L[i] && mau.length < C.SO_AD_MAU) { mau.push(L[i]); them = true; }
  if (!them) break;
}
const cap = mau.map((a, i) => (i + 1) + '. ' + String(a.noi_dung).replace(/\s+/g, ' ').slice(0, C.DO_DAI));
const ai_body = {
  model: cfg.ai_model || 'deepseek-v4.1-flash', temperature: 0, stream: false,
  messages: [
    { role: 'system', content:
      'Bạn giúp chọn từ khoá để tìm quảng cáo mỹ phẩm và thực phẩm chức năng tiếng Khmer trên Meta Ad Library (Campuchia). ' +
      'Đọc các caption quảng cáo và đề xuất tối đa 20 từ khoá CHUNG mà người bán hay dùng: tên nhóm sản phẩm, thành phần, công dụng, vấn đề da/sức khoẻ. ' +
      'Quy tắc: từ phải xuất hiện NGUYÊN VĂN trong ít nhất một caption; ưu tiên tiếng Khmer; 1–3 chữ; KHÔNG tên thương hiệu, tên shop, tên người, giá, số điện thoại, địa danh; ' +
      'KHÔNG lặp lại từ trong danh sách đã dùng. Chỉ trả về MỘT object JSON dạng {"tu_khoa":[{"tu":"từ gốc","nghia":"nghĩa tiếng Việt ngắn"}]}, không giải thích.' },
    { role: 'user', content: 'Từ khoá đã dùng: ' + JSON.stringify(daDung) + '\n\nCaption:\n' + cap.join('\n') },
  ],
};
return [{ json: { ...cd, ai_body, so_ad_mau: mau.length, tu_da_dung: daDung } }];
