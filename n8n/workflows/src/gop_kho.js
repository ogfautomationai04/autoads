// Gop ket qua luot nay vao kho ad (cong don qua cac luot).
//  - Ad moi: ghi ngay_phat_hien = hom nay (hoac ngay thu thap goc neu nap tu POC).
//  - Ad da co ma luot nay van thay (SearchAPI chi tra ad dang chay): cap nhat lan_cuoi_thay, dang_chay.
//  - Ad bi chan / bi bo qua KHONG vao kho -> luot sau se kiem lai.
// __CHUAN_HOA_MOI__
const cfg = $('Cấu hình').first().json;
const homNay = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Phnom_Penh' }).format(new Date());
const kho = new Map(($('Kho hiện tại').first().json.ads || []).map((a) => [String(a.ad_library_id), a]));
const nguon = cfg.nguon_kho || 'n8n';
let soMoi = 0, soCapNhat = 0;

const BO = new Set(['blocked', 'bo_qua_do_bi_chan', 'khong_co_ad_moi', 'loi', '']);
for (const i of $input.all()) {
  const a = i.json;
  if (!a.ad_library_id || BO.has(a.verify_status || '')) continue;
  const id = String(a.ad_library_id);
  const ngayGoc = (a.thu_thap_luc || '').slice(0, 10) || homNay;
  const rec = {
    ad_library_id: id,
    ad_url: a.ad_url || 'https://www.facebook.com/ads/library/?id=' + id,
    page_id: a.page_id, page_name: a.page_name, noi_dung: a.body_text,
    tu_khoa: a.tu_khoa, dau_hieu_khmer: a.dau_hieu_khmer,
    start_date: a.start_date, end_date: a.end_date, dang_chay: String(a.is_active).toLowerCase(),
    nen_tang: a.platforms, cta: a.cta_text, landing: a.link_url, media: a.media_type,
    category: a.category || '', product_group: a.product_group || '', ai_relevance: a.ai_relevance || '',
    confidence: a.confidence ?? '', cong_dung: a.cong_dung || '', thong_diep_chinh: a.thong_diep_chinh || '',
    content_label: a.content_label || '', co_khuyen_mai: a.co_khuyen_mai ?? '', language: a.language || '',
    ly_do_ai: a.reason || '', id_trang_thai: a.verify_status || 'chua_kiem', co_o_KH: a.o_cam || 'chua_kiem',
    ...Object.fromEntries(KEYS_MOI.map((k) => [k, a[k] ?? ''])),   // truong insight AI (sub_category, hook, gia...)
    ngay_phat_hien: nguon === 'n8n' ? homNay : ngayGoc, lan_cuoi_thay: nguon === 'n8n' ? homNay : ngayGoc, nguon,
  };
  if (kho.has(id)) {
    const cu = kho.get(id);
    kho.set(id, { ...cu, ...Object.fromEntries(Object.entries(rec).filter(([, v]) => v !== '' && v !== undefined && v !== null)),
      ngay_phat_hien: cu.ngay_phat_hien, nguon: cu.nguon });
    soCapNhat++;
  } else { kho.set(id, rec); soMoi++; }
}

// Ad da co trong kho ma luot nay SearchAPI van tra ve (= van dang chay): cap nhat lan cuoi thay.
let soThayLai = 0;
try {
  for (const i of $('Lọc ad tiếng Khmer').all()) {
    const id = String(i.json.ad_library_id || '');
    const cu = kho.get(id);
    if (cu && cu.lan_cuoi_thay !== homNay && nguon === 'n8n') {
      kho.set(id, { ...cu, lan_cuoi_thay: homNay, dang_chay: 'true', end_date: i.json.end_date || cu.end_date });
      soThayLai++;
    }
  }
} catch (e) { /* workflow nap POC khong co node nay */ }

const ads = [...kho.values()];
return [{ json: { ads, cap_nhat_luc: new Date().toISOString(), hom_nay: homNay,
  so_ad_trong_kho: ads.length, so_ad_moi_luot_nay: soMoi, so_ad_cap_nhat: soCapNhat, so_ad_thay_lai: soThayLai } }];
