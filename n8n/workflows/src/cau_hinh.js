// CAU HINH LUOT CHAY - sua o day truoc khi demo.
// Gioi han da duoc phap che duyet (KE_HOACH_XIN_PHE_DUYET.md muc 3): tuan tu, >= 15 giay/request,
// toi da 100 ID moi lan, dung ngay khi gap captcha / trang dang nhap.
const ngay = (d) => new Date(Date.now() - d * 86400000).toISOString().slice(0, 10);
// Tu khoa: uu tien file do vong lap "Toi uu tu khoa" ghi (kho/../tu_khoa/keyword_chon.json, doc o node truoc).
// Khong co file -> danh sach luc build (toi_uu_keyword/keyword_chon.csv).
const TU_KHOA_BUILD = __TU_KHOA__;
let tuKhoa = TU_KHOA_BUILD, nguonTuKhoa = 'build';
try {
  const it = $input.first();
  if (it && it.binary && it.binary.data) {
    const d = JSON.parse((await this.helpers.getBinaryDataBuffer(0, 'data')).toString('utf8'));
    const ds = (Array.isArray(d) ? d[0] : d).tu_khoa;
    if (Array.isArray(ds) && ds.length) { tuKhoa = ds.map(String).filter(Boolean).slice(0, 30); nguonTuKhoa = 'file_chon:' + ((Array.isArray(d) ? d[0] : d).nguon || ''); }
  }
} catch (e) { /* giu danh sach build */ }
// AI: mac dinh relay vilao. Workflow "Chay quet (nhap key)" cho nguoi chay chon base URL + model tren form
// (node 'Enter API keys to run', trung FORM_KEY_NODE trong build_workflow.py). Key KHONG dua vao day.
let aiBase = 'https://api.vilao.ai/v1', aiModel = 'deepseek-v4.1-flash', aiNguon = 'cau_hinh', aiCanhBao = '';
const urlAnToan = (u) => {   // chi https, ten mien that: chan localhost, IP, mang noi bo (tranh server goi vao dich vu noi bo kem key)
  try {
    const x = new URL(u), h = x.hostname.toLowerCase();
    return x.protocol === 'https:' && h.includes('.') && !/^[\d.]+$/.test(h) && !h.includes(':') && h !== 'localhost' &&
      !/\.(local|internal|localhost|lan|home|corp)$/.test(h) && !x.username && !x.password;
  } catch (e) { return false; }
};
let f = null;
try { f = $('Enter API keys to run').first().json; } catch (e) { /* khong chay tu form -> giu mac dinh */ }
if (f) {
  const chon = String(f['AI base URL'] || '');
  let base = chon.includes('api.deepseek.com') ? 'https://api.deepseek.com'
    : chon.startsWith('Custom') ? String(f['Custom AI base URL'] || '').trim() : aiBase;
  base = base.replace(/\/+$/, '').replace(/\/chat\/completions$/, '');
  const chonModel = String(f['AI model'] || '').split(' — ')[0].trim();   // nhan dropdown: "ten — mo ta"
  const model = chonModel === 'Custom' ? String(f['Custom AI model'] || '').trim()
    : chonModel === 'Auto' || !chonModel ? '' : chonModel;
  if (chonModel === 'Custom' && !model) throw new Error('AI model is "Custom" but no model name was entered. Run stopped.');
  // URL sai -> DUNG ngay (khong roi ve relay mac dinh, vi nhu vay key se bi gui toi nha cung cap nguoi chay khong chon)
  if (!urlAnToan(base)) throw new Error('AI base URL is invalid: use https:// with a public domain name (no IP, localhost or internal host). Run stopped, nothing was sent.');
  aiBase = base; aiNguon = 'form';
  if (model && !/^[\w.:\/-]{1,80}$/.test(model)) throw new Error('AI model name is invalid. Run stopped.');
  aiModel = model || (aiBase === 'https://api.deepseek.com' ? 'deepseek-chat' : aiModel);
}
return [{
  json: {
    tu_khoa: tuKhoa,
    nguon_tu_khoa: nguonTuKhoa,
    country: 'KH',
    // Lay AD MOI: sap xep moi nhat truoc + chi lay ad tu ngay nay (SearchAPI: sort_by, start_date).
    sap_xep: 'most_recent',
    tu_ngay: ngay(2),              // hom kia -> du phong ad duoc Meta lap chi muc tre
    so_trang_toi_da: 1,            // trang SearchAPI toi da / tu khoa (~30 ad/trang). Demo 1, chay that 3.
    so_id_kiem_toi_da: 30,         // so ad dua qua Puppeteer + AI trong luot nay (~3 ad/tu khoa, ~8-10 phut)
    gioi_han_cung_id: 100,         // tran da duyet, khong vuot du sua so_id_kiem_toi_da
    // Google Sheet nhan bang tong hop: dan ID (doan giua /d/ va /edit trong link). De trong = bo qua.
    google_sheet_id: '',
    delay_giay: 15,                // >= 15 giay giua 2 request (Ad Library, Facebook) - da duyet
    // Lay tuong tac (workflow hang tuan): ScrapeCreators, 1 credit / trang 3 bai; Page rieng tu khong ton credit.
    tuong_tac: {
      tran_credit_moi_luot: 100,     // tran credit cho 1 luot (so Page toi da = tran / so_trang_moi_page)
      so_trang_moi_page: 4,          // toi da 4 trang = 12 bai gan nhat / Page
      tuoi_ad_toi_da_ngay: 180,      // ad chay lau hon: bai goc nam qua sau, khong lay
      margin_ngay: 7,                // tai lui qua ngay bat dau ad 7 ngay thi coi la da du sau
      min_cov: 0.5,                  // doan trung toi thieu 50% caption
      // Nguon bai: 'puppeteer' = phien dang nhap tai khoan rieng (phap che duyet 26/11, khong ton credit);
      //            'scrapecreators' = API tra phi. Phien loi / checkpoint -> tu chuyen sang ScrapeCreators.
      nguon_bai: 'puppeteer',
      puppeteer_so_page_toi_da: 10,  // so Page mo bang tai khoan rieng / luot (giu thap de tranh bi khoa)
      puppeteer_so_lan_cuon_toi_da: 25, // moi lan cuon cach >= 15 giay (~3 bai / lan cuon, ~7 phut / Page)
      // Edge that tren may (mo bang n8n/dang_nhap/mo_edge_debug.ps1). 192.168.65.254 = may host nhin tu Docker Desktop
      // (dung IP, Edge tu choi ten mien). De '' = khong dung Edge, chay Chromium trong Docker + file cookie.
      edge_debug_url: 'http://192.168.65.254:9222',
      uu_tien_chua_ket_luan: false,  // true = xu ly truoc cac Page co ad "Chua ket luan" (don ton dong)
    },
    // Phan tich sau (workflow "Phân tích sâu bằng AI"): AI doc lai caption ad da co trong kho de lay
    // subcategory, nhu cau, doi tuong, pain point, USP, angle, hook, gia, uu dai. Chi ad chua co cac truong nay.
    phan_tich: { so_ad_toi_da: 300, lam_lai_tat_ca: false },
    // Product Win Score (thang 100) - MO HINH THU NGHIEM, trong so chinh o day. Tieu chi thieu du lieu -> N/A,
    // trong so chia lai cho tieu chi con lai. San pham = thuong hieu + subcategory (khong co thuong hieu: Page + subcategory).
    win_score: {
      trong_so: { nhu_cau: 20, duy_tri: 25, nhan_rong: 20, khac_biet_usp: 15, gia_offer: 10, canh_tranh: 10 },
      so_ad_toi_thieu: 2,            // san pham it hon so ad nay khong cham diem (qua it du lieu)
      nguong: { uu_tien: 75, tiem_nang: 60, theo_doi: 45 },
    },
    // AI: relay api.vilao.ai (giong lan chay POC 20/11). Doi sang API chinh thuc:
    //   ai_base_url: 'https://api.deepseek.com', ai_model: 'deepseek-flash', ai_tat_thinking: true
    ai_base_url: aiBase,
    ai_model: aiModel,
    ai_nguon: aiNguon,             // 'form' = nguoi chay chon tren form chay quet
    ai_canh_bao: aiCanhBao,
    ai_tat_thinking: false,        // relay chua kiem tham so 'thinking' -> khong gui

    // Gia (USD). searchapi.io/pricing (doc 25/11/2026): ban theo GOI thang; don gia $4/1.000 o goi Developer.
    // AI: gia relay vilao CHUA BIET -> tam tinh theo gia DeepSeek chinh thuc (api-docs.deepseek.com, 25/11/2026, gio cao diem).
    gia: {
      searchapi_moi_1000_request: 4,
      goi_searchapi: [               // [ten, so request/thang, USD/thang]
        ['Developer', 10000, 40], ['Production', 35000, 100], ['BigData', 100000, 250], ['Scale', 250000, 500],
      ],
      deepseek_vao_moi_trieu_token: 0.30,
      deepseek_ra_moi_trieu_token: 1.20,
      puppeteer: 0,
    },
    // Gia dinh de uoc tinh chi phi thang o quy mo that (sua theo thuc te).
    quy_mo_that: {
      so_tu_khoa: tuKhoa.length,
      trang_moi_tu_khoa_hang_ngay: 3,          // phuong an A: ad moi moi ngay, toi da 3 trang/tu khoa
      request_quet_day_du_moi_luot: 1190,      // phuong an B/C: quet toan bo (do o POC 18/11)
      ad_moi_can_ai_moi_ngay: 50,              // gia dinh: so ad tieng Khmer MOI moi ngay
      // POC 20/11 do duoc 1122 vao / 316 ra. Tu 26/11 prompt hang ngay them truong insight (subcategory, USP, hook, gia...):
      // UOC TINH ~2800 vao / ~540 ra (prompt bo sung do duoc ~2213 vao / ~225 ra moi ad). Chua do tren prompt hang ngay moi.
      token_vao_moi_ad_poc: 2800,
      token_ra_moi_ad_poc: 540,
    },
    bat_dau: new Date().toISOString(),
  },
}];
