# Gop ket qua engagement tu 2 nguon vao danh sach ad can dung (khong goi API):
#   - file *_filtered_engagement.csv tao boi recompute_E_from_raw.py (ScrapeCreators, ad moi <= 45 ngay)
#   - evidence/E2_apify/matches_*.csv moi nhat (Apify, ad cu hon)
# Chi ghi de len ad dang o trang thai 'Chua kiem' hoac 'Chua ket luan'. Them cot engagement_nguon.
#   python -X utf8 scripts\merge_engagement_final.py --base evidence\C_ai_filter\results_..._filtered_engagement.csv --apify evidence\E2_apify\matches_1120_1005.csv
import argparse, csv, os
from collections import Counter

ap = argparse.ArgumentParser()
ap.add_argument("--base", required=True)
ap.add_argument("--apify", required=True)
ap.add_argument("--overlay", default="",
                help="CSV *_RECOMPUTED.csv cua lan ScrapeCreators chay lai (tai sau hon): ghi de ad dang 'Chua kiem' / 'Chua ket luan' / 'Khong khop (cua so ngay)'")
a = ap.parse_args()


def rd(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from page_status import private_pages

base = rd(a.base)
apf = {r["ad_library_id"]: r for r in rd(a.apify)}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
page_of = {r["ad_library_id"]: r["page_id"] for r in rd(os.path.join(ROOT, "evidence", "B_searchapi", "ads_B_searchapi.csv"))}
priv = private_pages()  # Page da tham do la RIENG TU (probe_private_pages.py)
cols = list(base[0].keys())
if "engagement_nguon" not in cols:
    cols.append("engagement_nguon")
out = []
for r in base:
    r = dict(r)
    r.setdefault("engagement_nguon", "")
    old = r["engagement_trang_thai"]
    x = apf.get(r["ad_library_id"])
    if old in ("Chưa kiểm", "Chưa kết luận") and x:
        k = x["ket_luan"]
        if k == "KHOP":
            r.update(engagement_trang_thai="Có", like=x.get("like_count", ""), share=x.get("share_count", ""),
                     view=x.get("view_count", ""), bai_viet_url=x.get("post_url", ""),
                     engagement_ghi_chu="Số của BÀI VIẾT (organic + mọi ad dùng chung bài), KHÔNG phải riêng ad. 'view' chỉ có với bài video; không lấy comment",
                     engagement_nguon="Apify")
        elif k.startswith("KHONG KHOP"):
            r.update(engagement_trang_thai="Không khớp bài nào (cửa sổ ngày ad chạy)",
                     engagement_ghi_chu="Có bài trong cửa sổ [ngày ad -2, +7] nhưng không bài nào khớp: nghi dark post, CHƯA chắc (bài boost đăng trước cửa sổ sẽ bị bỏ sót)",
                     engagement_nguon="Apify")
        elif k.startswith("BO QUA"):
            r.update(engagement_trang_thai="Chưa kiểm", engagement_ghi_chu="Bỏ qua vì hết ngân sách Apify, chưa kiểm", engagement_nguon="Apify (bỏ qua)")
        else:
            r.update(engagement_trang_thai="Chưa kết luận", engagement_ghi_chu=k, engagement_nguon="Apify")
    elif old == "Chưa kiểm" and page_of.get(r["ad_library_id"]) in priv:
        r.update(engagement_trang_thai="Chưa đọc được", engagement_nguon="probe_private_pages",
                 engagement_ghi_chu="Page ở chế độ riêng tư (đã thăm dò, API báo 'Profile is private'), KHÔNG phải dark post")
    elif old not in ("Chưa kiểm",):
        r["engagement_nguon"] = r["engagement_nguon"] or "ScrapeCreators"
    out.append(r)

# ----- lop ghi de: ScrapeCreators chay lai (tai NGUOC toi truoc ngay ad >= 7 ngay) -----
if a.overlay:
    ov = {x["ad_library_id"]: x for x in rd(a.overlay)}
    weak = ("Chưa kiểm", "Chưa kết luận", "Không khớp bài nào (cửa sổ ngày ad chạy)")
    for r in out:
        x = ov.get(r["ad_library_id"])
        if not x or r["engagement_trang_thai"] not in weak:
            continue
        k = x["ket_luan"]
        if k == "KHOP":
            r.update(engagement_trang_thai="Có", like=x.get("like_count", ""), share=x.get("share_count", ""), view=x.get("view_count", ""),
                     bai_viet_url=x.get("post_url", ""), engagement_nguon="ScrapeCreators (chạy lại 20/11)",
                     engagement_ghi_chu="Số của BÀI VIẾT (organic + mọi ad dùng chung bài), KHÔNG phải riêng ad. 'view' chỉ có với bài video")
        elif k.startswith("KHONG KHOP"):
            r.update(engagement_trang_thai="Không khớp bài nào (đã tải đủ sâu)", engagement_nguon="ScrapeCreators (chạy lại 20/11)",
                     engagement_ghi_chu="Đã tải ngược tới ≥7 ngày trước ngày ad chạy, không bài nào khớp: nghi dark post (chưa kiểm chứng trực tiếp)")
        elif k.startswith("CHUA DU SAU"):
            if r["engagement_trang_thai"] == "Chưa kiểm":
                r["engagement_trang_thai"] = "Chưa kết luận"
            r["engagement_nguon"] = "ScrapeCreators (chạy lại 20/11)"
            r["engagement_ghi_chu"] = (r["engagement_ghi_chu"] + " | " if r["engagement_ghi_chu"] else "") + \
                "Đã thử tải sâu bằng ScrapeCreators nhưng Page đăng quá nhiều (90 bài chưa lùi tới ngày ad) — chưa kết luận"

p = os.path.splitext(a.base)[0].replace("_engagement", "") + "_engagement_final.csv"
import time
try:
    f = open(p, "w", encoding="utf-8-sig", newline="")
except PermissionError:  # file dang mo trong Excel -> ghi file moi co gio, khong bat nguoi dung dong file
    p = p.replace(".csv", "_%s.csv" % time.strftime("%H%M"))
    f = open(p, "w", encoding="utf-8-sig", newline="")
with f:
    w = csv.DictWriter(f, fieldnames=cols, quoting=csv.QUOTE_ALL)
    w.writeheader(); w.writerows(out)
c = Counter(r["engagement_trang_thai"] for r in out)
print("Da ghi", p)
for k, v in c.most_common():
    print("  %-48s %d" % (k, v))
print("Nguon:", dict(Counter(r["engagement_nguon"] or "-" for r in out)))
