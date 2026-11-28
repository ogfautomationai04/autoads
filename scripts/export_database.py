# -*- coding: utf-8 -*-
"""Xuat toan bo du lieu da crawl ra 1 file Excel + CSV.

Nguon:
  n8n/output/kho/ads_master.json          kho ad tieng Khmer da phan loai AI (cong don qua cac luot n8n)
  evidence/B_searchapi/ads_B_searchapi.csv  du lieu goc SearchAPI 18/11 (692 ad, ca ad bi loai)
  evidence/B_searchapi/ads_B_kh_filter.csv  ly do giu/loai cua bo loc ad tieng Khmer
Ket qua: n8n/output/database/meta_ads_khmer_<ngay>.xlsx (+ .csv cua kho)
Chay:  python scripts/export_database.py
"""
import csv, json, os, datetime
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KHO = os.path.join(ROOT, "n8n", "output", "kho", "ads_master.json")
RAW = os.path.join(ROOT, "evidence", "B_searchapi", "ads_B_searchapi.csv")
KHF = os.path.join(ROOT, "evidence", "B_searchapi", "ads_B_kh_filter.csv")
OUT = os.path.join(ROOT, "n8n", "output", "database")

COLS_KHO = [  # (truong, tieu de, do rong, giai thich)
    ("giu_lai", "Giữ lại (MP/TPCN)", 10, "có = AI xếp mỹ phẩm hoặc TPCN và không 'irrelevant'"),
    ("ad_library_id", "Ad ID", 18, "ID quảng cáo trên Meta Ad Library"),
    ("ad_url", "Link Ad Library", 30, "Mở để xem ad"),
    ("page_id", "Page ID", 17, ""),
    ("page_name", "Page", 28, "Tên Page chạy quảng cáo"),
    ("noi_dung", "Caption (gốc)", 60, "Nội dung quảng cáo, giữ nguyên ngôn ngữ"),
    ("like", "Like", 9, "Tổng reaction của BÀI VIẾT gốc trên Page (không phải riêng ad); trống = không có số, xem cột trạng thái"),
    ("share", "Share", 8, "Lượt chia sẻ của BÀI VIẾT gốc"),
    ("view", "View", 10, "Lượt xem video của BÀI VIẾT gốc (chỉ có với bài video)"),
    ("thong_diep_chinh", "Thông điệp chính (AI, tiếng Việt)", 45, "AI tóm thông điệp bán hàng, ≤15 từ, không thêm ý"),
    ("category", "Danh mục (AI)", 11, "my_pham / tpcn / khac"),
    ("product_group", "Nhóm sản phẩm (AI)", 18, ""),
    ("cong_dung", "Công dụng (AI)", 30, "0–3 nhãn công dụng ad nêu ra, cách nhau bằng |"),
    ("content_label", "Cách triển khai (AI)", 20, "review / testimonial / gioi_thieu_cong_dung / khuyen_mai / tu_van / su_kien_thuong_hieu / khac"),
    ("co_khuyen_mai", "Có khuyến mãi (AI)", 11, "True / False; trống = AI không trả lời"),
    ("ai_relevance", "Mức liên quan (AI)", 12, "relevant / borderline / irrelevant"),
    ("confidence", "Độ tin cậy AI", 10, "0–1, do AI tự đánh giá"),
    ("ly_do_ai", "Lý do AI", 40, ""),
    ("language", "Ngôn ngữ", 8, "km / vi / en / other"),
    ("start_date", "Ngày bắt đầu chạy", 12, "Theo Meta Ad Library"),
    ("so_ngay_chay", "Số ngày chạy", 10, "Từ ngày bắt đầu đến lần cuối hệ thống thấy ad còn chạy"),
    ("dang_chay", "Đang chạy", 9, "Lần cuối thấy"),
    ("ngay_phat_hien", "Ngày phát hiện", 12, "Ngày ad lần đầu vào kho"),
    ("lan_cuoi_thay", "Lần cuối thấy", 12, ""),
    ("nen_tang", "Nền tảng", 22, ""),
    ("cta", "Nút CTA", 14, ""),
    ("landing", "Landing page", 30, ""),
    ("media", "Loại media", 9, "image / video / carousel"),
    ("tu_khoa", "Từ khoá tìm ra", 18, "Từ khoá SearchAPI trả về ad này"),
    ("dau_hieu_khmer", "Dấu hiệu Khmer", 16, "Vì sao ad được coi là ad tiếng Khmer"),
    ("id_trang_thai", "Kiểm ID trên web", 13, "ok / not_found_web / chua_kiem (ad POC chưa kiểm lại)"),
    ("co_o_KH", "Có phân phối ở KH", 11, "co / khong / khong_xac_dinh / chua_kiem"),
    ("nguon", "Nguồn", 10, "poc_18_11 = đợt POC; n8n = lượt chạy hằng ngày"),
    ("engagement_trang_thai", "Tương tác: trạng thái", 16, "Có / Không khớp bài nào / Không đọc được / Chưa kết luận / Chưa kiểm"),
    ("bai_viet_url", "Tương tác: link bài viết", 30, "Bài viết trên Page khớp nội dung với ad"),
    ("engagement_ghi_chu", "Tương tác: ghi chú", 45, "Vì sao có / không có số"),
    ("engagement_kiem_dot", "Tương tác: đợt kiểm", 12, ""),
]


def so_ngay(a):
    try:
        s = datetime.date.fromisoformat(str(a.get("start_date", ""))[:10])
        e = datetime.date.fromisoformat(str(a.get("lan_cuoi_thay", ""))[:10])
        return (e - s).days + 1
    except Exception:
        return ""


def sheet(ws, header, rows, widths, wrap_cols=()):
    ws.append(header)
    for r in rows:
        ws.append(r)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="2F6FDE")
        c.alignment = Alignment(vertical="center", wrap_text=True)
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = ws.dimensions
    for col in wrap_cols:
        for cell in ws[get_column_letter(col)][1:]:
            cell.alignment = Alignment(wrap_text=True, vertical="top")


def main():
    d = json.load(open(KHO, encoding="utf-8"))
    o = d[0] if isinstance(d, list) else d
    ads = o["ads"]
    eng_p = os.path.join(ROOT, "evidence", "E_engagement", "engagement_tong_hop.csv")
    eng = {r["ad_library_id"]: r for r in csv.DictReader(open(eng_p, encoding="utf-8-sig"))} if os.path.exists(eng_p) else {}
    for a in ads:
        a["giu_lai"] = "có" if a.get("category") in ("my_pham", "tpcn") and a.get("ai_relevance") != "irrelevant" else "không"
        a["so_ngay_chay"] = so_ngay(a)
        # Tuong tac: uu tien so trong kho (workflow n8n "Lay tuong tac" ghi vao), khong co thi lay file tong hop.
        if a.get("engagement_trang_thai"):
            e = dict(a, engagement_kiem_dot=a.get("engagement_kiem_luc", ""))
        else:
            e = eng.get(a["ad_library_id"], {})
        for k in ("like", "share", "view"):
            v = str(e.get(k, "") or "")
            a[k] = int(v) if v.isdigit() else ""
        for k in ("engagement_trang_thai", "bai_viet_url", "engagement_ghi_chu", "engagement_kiem_dot"):
            a[k] = e.get(k, "") or ("Chưa kiểm" if k == "engagement_trang_thai" else "")
    ads.sort(key=lambda a: (a["giu_lai"] != "có", a.get("category", ""), a.get("product_group", ""), a.get("page_name", "")))
    raw = list(csv.DictReader(open(RAW, encoding="utf-8-sig")))
    khf = {r["ad_library_id"]: r for r in csv.DictReader(open(KHF, encoding="utf-8-sig"))}
    os.makedirs(OUT, exist_ok=True)
    tag = datetime.date.today().isoformat()

    wb = Workbook()
    hd = wb.active; hd.title = "Huong_dan"
    giu = [a for a in ads if a["giu_lai"] == "có"]
    info = [
        ["Database quảng cáo Meta – ad tiếng Khmer (mỹ phẩm, TPCN)"],
        ["Xuất lúc", datetime.datetime.now().strftime("%Y-%m-%d %H:%M")],
        ["Kho cập nhật lúc (UTC)", o.get("cap_nhat_luc", "")],
        [],
        ["Sheet", "Nội dung", "Số dòng"],
        ["kho_ad_khmer", "Toàn bộ ad tiếng Khmer trong kho, đã phân loại AI (ad giữ lại xếp trước)", len(ads)],
        ["my_pham_tpcn", "Chỉ ad mỹ phẩm / TPCN (cột Giữ lại = có)", len(giu)],
        ["co_tuong_tac", "Ad có số like / share / view (của bài viết gốc), xếp theo like giảm dần",
         sum(1 for a in ads if a.get("engagement_trang_thai") == "Có")],
        ["goc_searchapi_18_11", "Dữ liệu gốc SearchAPI ngày 18/11, gồm cả ad bị bộ lọc tiếng Khmer loại (cột Bộ lọc Khmer)", len(raw)],
        ["giai_thich_cot", "Ý nghĩa từng cột", len(COLS_KHO)],
        [],
        ["Lưu ý"],
        ["", "Số ad là số quảng cáo QUAN SÁT ĐƯỢC trên Meta Ad Library, không phải doanh số / chi tiêu."],
        ["", "Các cột (AI) do AI phân loại qua relay api.vilao.ai (deepseek-v4.1-flash), chưa có người duyệt."],
        ["", "Ad nguồn poc_18_11 chưa được kiểm lại bằng Puppeteer; 'Đang chạy' là trạng thái ngày 18/11."],
        ["", "'Ad tiếng Khmer' = có dấu hiệu Khmer trong ad, không chứng minh ad phân phối ở Campuchia."],
        ["", "Like / Share / View: Meta Ad Library KHÔNG công bố tương tác của quảng cáo. Số ở đây lấy từ BÀI VIẾT gốc trên Page "
             "có nội dung trùng ad (qua ScrapeCreators), gồm cả tương tác tự nhiên — không phải riêng của ad. "
             "Ad không có số: xem cột 'Tương tác: trạng thái' và 'ghi chú' (dark post, Page riêng tư, chưa kiểm...)."],
    ]
    for r in info:
        hd.append(r)
    hd["A1"].font = Font(bold=True, size=14)
    for c in hd[5]:
        c.font = Font(bold=True)
    hd.column_dimensions["A"].width = 24; hd.column_dimensions["B"].width = 95; hd.column_dimensions["C"].width = 10

    keys = [c[0] for c in COLS_KHO]
    head = [c[1] for c in COLS_KHO]
    widths = [c[2] for c in COLS_KHO]
    wrap = [keys.index("noi_dung") + 1, keys.index("thong_diep_chinh") + 1, keys.index("ly_do_ai") + 1]
    sheet(wb.create_sheet("kho_ad_khmer"), head, [[a.get(k, "") for k in keys] for a in ads], widths, wrap)
    sheet(wb.create_sheet("my_pham_tpcn"), head, [[a.get(k, "") for k in keys] for a in giu], widths, wrap)
    co_tt = sorted([a for a in ads if a.get("engagement_trang_thai") == "Có"], key=lambda a: -(a["like"] or 0))
    sheet(wb.create_sheet("co_tuong_tac"), head, [[a.get(k, "") for k in keys] for a in co_tt], widths, wrap)

    rk = list(raw[0].keys()) + ["kh_filter", "kh_signals"]
    sheet(wb.create_sheet("goc_searchapi_18_11"), rk,
          [[r.get(k, "") for k in raw[0].keys()] + [khf.get(r["ad_library_id"], {}).get("kh_filter", ""),
                                                   khf.get(r["ad_library_id"], {}).get("kh_signals", "")] for r in raw],
          [18, 30, 17, 28, 60] + [14] * (len(rk) - 5), [5])
    gc = wb.create_sheet("giai_thich_cot")
    gc.append(["Cột", "Tên trường", "Giải thích"])
    for k, h, _, e in COLS_KHO:
        gc.append([h, k, e])
    gc.append(["Bộ lọc Khmer (sheet gốc)", "kh_filter", "keep = giữ; drop_vn_landing = landing .vn; drop_no_khmer_signal = không có dấu hiệu Khmer; drop_removed_keyword = chỉ tìm ra bởi từ khoá tiếng Việt đã bỏ"])
    for c in gc[1]:
        c.font = Font(bold=True)
    gc.column_dimensions["A"].width = 32; gc.column_dimensions["B"].width = 20; gc.column_dimensions["C"].width = 100

    xlsx = os.path.join(OUT, "meta_ads_khmer_%s.xlsx" % tag)
    wb.save(xlsx)
    with open(os.path.join(OUT, "kho_ad_khmer_%s.csv" % tag), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(head)
        for a in ads:
            w.writerow([a.get(k, "") for k in keys])
    print("OK", xlsx, "| kho", len(ads), "| giu", len(giu), "| goc", len(raw))


if __name__ == "__main__":
    main()
