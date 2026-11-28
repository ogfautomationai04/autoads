// Chi phi luot chay + uoc tinh chi phi thang cho 3 phuong an quet.
const cfg = $('Cấu hình').first().json;
const g = cfg.gia, q = cfg.quy_mo_that;
const ads = $input.all().map((i) => i.json).filter((a) => a.ad_library_id);
const reqSearch = $('SearchAPI: tìm ad').all().length;     // moi trang = 1 request
const nThuThap = $('Chuẩn hoá ad').all().length;
const nKhmer = $('Lọc ad tiếng Khmer').all().length;
const tokIn = ads.reduce((s, a) => s + (Number(a.ai_token_vao) || 0), 0);
const tokOut = ads.reduce((s, a) => s + (Number(a.ai_token_ra) || 0), 0);
const nAI = ads.filter((a) => Number(a.ai_token_vao) > 0).length;
const reqPup = ads.reduce((s, a) => s + (a.nhat_ky_request || []).length, 0);
const r4 = (x) => Math.round(x * 10000) / 10000;
const r2 = (x) => Math.round(x * 100) / 100;

const cSearch = reqSearch * g.searchapi_moi_1000_request / 1000;
const cAI = tokIn * g.deepseek_vao_moi_trieu_token / 1e6 + tokOut * g.deepseek_ra_moi_trieu_token / 1e6;

// AI / ad: dung token do duoc o luot nay neu co, khong thi dung so POC.
const inPerAd = nAI ? tokIn / nAI : q.token_vao_moi_ad_poc;
const outPerAd = nAI ? tokOut / nAI : q.token_ra_moi_ad_poc;
const aiPerAd = inPerAd * g.deepseek_vao_moi_trieu_token / 1e6 + outPerAd * g.deepseek_ra_moi_trieu_token / 1e6;
const aiThang = 30 * q.ad_moi_can_ai_moi_ngay * aiPerAd;

// Goi SearchAPI nho nhat du cho so request/thang (SearchAPI ban theo goi).
const goi = (reqThang) => {
  const p = g.goi_searchapi.find((x) => x[1] >= reqThang) || g.goi_searchapi[g.goi_searchapi.length - 1];
  return { goi: p[0] + ' (' + p[1].toLocaleString('en') + ' request/thang)', usd_goi: p[2] };
};
const phuongAn = (ten, reqThang, ghiChu) => {
  const p = goi(reqThang);
  return { phuong_an: ten, request_searchapi_thang: Math.round(reqThang), theo_don_gia_usd: r2(reqThang * g.searchapi_moi_1000_request / 1000),
    goi_searchapi_can: p.goi, searchapi_usd_thang: p.usd_goi, deepseek_usd_thang: r2(aiThang),
    tong_usd_thang: r2(p.usd_goi + aiThang), ghi_chu: ghiChu };
};

const s = {
  luot_chay: { bat_dau: cfg.bat_dau, ket_thuc: new Date().toISOString(), tu_khoa: cfg.tu_khoa.join(', '),
    sap_xep: cfg.sap_xep, tu_ngay: cfg.tu_ngay, trang_toi_da_moi_tu_khoa: cfg.so_trang_toi_da },
  so_lieu: { request_searchapi: reqSearch, ad_thu_thap: nThuThap, ad_tieng_khmer: nKhmer, ad_da_kiem: ads.length,
    id_ok: ads.filter((a) => a.verify_status === 'ok').length,
    id_khong_con: ads.filter((a) => a.verify_status === 'not_found_web').length,
    co_o_KH: ads.filter((a) => a.o_cam === 'co').length,
    bi_chan: ads.filter((a) => a.verify_status === 'blocked').length,
    bo_qua_do_bi_chan: ads.filter((a) => a.verify_status === 'bo_qua_do_bi_chan').length,
    giu_lai_my_pham_tpcn: ads.filter((a) => a.verify_status === 'ok' && ['my_pham', 'tpcn'].includes(a.category)
      && a.ai_relevance !== 'irrelevant').length,
    loi_ai: ads.filter((a) => a.ai_loi).length },
  chi_phi_luot_nay_usd: { searchapi: r4(cSearch) + ' (' + reqSearch + ' request, theo don gia)',
    puppeteer: '0 (' + reqPup + ' request, may cong ty)',
    deepseek: r4(cAI) + ' (' + tokIn + ' token vao, ' + tokOut + ' token ra)', tong: r4(cSearch + cAI) },
  uoc_tinh_thang_usd: {
    gia_dinh: q.so_tu_khoa + ' tu khoa; ' + q.ad_moi_can_ai_moi_ngay + ' ad moi/ngay qua AI (~' + Math.round(inPerAd) + '/' +
      Math.round(outPerAd) + ' token vao/ra moi ad; AI qua ' + cfg.ai_base_url + ' tam tinh theo gia DeepSeek chinh thuc gio cao diem); SearchAPI tinh theo goi thang nho nhat du dung',
    cac_phuong_an: [
      phuongAn('A. Hang ngay, chi ad moi (most_recent + start_date, <= ' + q.trang_moi_tu_khoa_hang_ngay + ' trang/tu khoa)',
        30 * q.so_tu_khoa * q.trang_moi_tu_khoa_hang_ngay, 'Phuong an de xuat; dung luong thuc te thuong thap hon tran'),
      phuongAn('B. Hang tuan, quet day du', 4.33 * q.request_quet_day_du_moi_luot, 'Bat ca ad cu, chay lau'),
      phuongAn('C. Hang ngay, quet day du', 30 * q.request_quet_day_du_moi_luot, 'Ton nhat, it can thiet neu da co A'),
    ],
  },
};
return [{ json: s }];
