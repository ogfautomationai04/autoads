// Chon ad can lay tuong tac (like/share/view cua BAI VIET goc tren Page) va gom theo Page.
//  - Chi ad my pham / TPCN, trang thai "Chua kiem" hoac "Chua ket luan", chay <= tuoi_ad_toi_da ngay.
//  - Page co ad moi nhat duoc xu ly truoc; tran credit moi luot: so Page <= tran / so_trang_moi_page.
const cfg = $('Cấu hình').first().json;
const e = cfg.tuong_tac;
const ads = $('Kho hiện tại').first().json.ads || [];
const now = Date.now();
const ts = (d) => Date.parse(String(d || '').slice(0, 10) + 'T00:00:00Z');
const CAN = new Set(e.chi_chua_ket_luan ? ['Chưa kết luận'] : ['', 'Chưa kiểm', 'Chưa kết luận']);
// Ad "Chua ket luan" da duoc Puppeteer cuon het so lan trong N ngay gan day: cuon lai cung khong lui sau hon -> bo qua
// (tranh chon lai dung Page do o luot sau). 0 = tat.
const boQua = Number(e.bo_qua_da_cuon_ngay) || 0;
const daCuon = (a) => boQua > 0 && a.engagement_nguon === 'puppeteer' && a.engagement_trang_thai === 'Chưa kết luận'
  && (now - ts(a.engagement_kiem_luc)) / 86400000 < boQua;
const chon = ads.filter((a) => ['my_pham', 'tpcn'].includes(a.category) && a.ai_relevance !== 'irrelevant'
  && CAN.has(a.engagement_trang_thai || '') && !daCuon(a) && !isNaN(ts(a.start_date))
  && (now - ts(a.start_date)) / 86400000 <= e.tuoi_ad_toi_da_ngay);
const pages = new Map();
for (const a of chon) {
  const p = pages.get(a.page_id) || { page_id: a.page_id, page_name: a.page_name, ads: [], moi_nhat: 0, min_start_ts: Infinity };
  p.ads.push({ ad_library_id: a.ad_library_id, noi_dung: a.noi_dung || '', start_date: String(a.start_date).slice(0, 10) });
  p.moi_nhat = Math.max(p.moi_nhat, ts(a.start_date));
  p.min_start_ts = Math.min(p.min_start_ts, ts(a.start_date) / 1000);
  pages.set(a.page_id, p);
}
// Uu tien Page co ad "Chua kiem" (chua tung tai), roi Page co ad moi nhat.
const chuaKiem = (p) => p.ads.some((x) => (ads.find((a) => a.ad_library_id === x.ad_library_id) || {}).engagement_trang_thai !== 'Chưa kết luận');
const uuTien = (p) => (e.uu_tien_chua_ket_luan ? !chuaKiem(p) : chuaKiem(p));
const ds = [...pages.values()].sort((x, y) => (uuTien(y) - uuTien(x)) || (y.moi_nhat - x.moi_nhat));
// Puppeteer: tran = so Page mo bang tai khoan rieng. ScrapeCreators (hoac du phong khi phien loi): tran credit.
const soPageCredit = Math.floor(e.tran_credit_moi_luot / Math.max(1, e.so_trang_moi_page));
const soPage = Math.max(0, e.nguon_bai === 'puppeteer' ? Math.min(Number(e.puppeteer_so_page_toi_da) || 10, soPageCredit) : soPageCredit);
const lay = ds.slice(0, soPage).map((p) => ({ json: { ...p, posts: [], cursor: '', so_trang: 0, credit: 0, dung: '', tiep: true } }));
return lay.length ? lay : [{ json: { khong_co_page: true, ads: [] } }];
