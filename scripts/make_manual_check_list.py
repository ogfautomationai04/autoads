# Tao DANH SACH KIEM TAY: ad 'khong khop bai nao' co that su la dark post khong?
# Moi dong = 1 ad + link Page + link Ad Library + cua so ngay can xem + caption de doi chieu + cot de dien ket qua.
# Chon: ad o trang thai 'Khong khop bai nao (da tai du sau)' (da tai nguoc >= 7 ngay truoc ngay ad), moi Page 1 ad, ad gan day truoc
#       (de cuon timeline Page it nhat).
#   python -X utf8 scripts\make_manual_check_list.py --final <file *_engagement_final.csv> --n 10
import argparse, csv, datetime as dt, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADS = os.path.join(ROOT, "evidence", "B_searchapi", "ads_B_searchapi.csv")
OUT = os.path.join(ROOT, "evidence", "E_engagement")


def rd(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


ap = argparse.ArgumentParser()
ap.add_argument("--final", required=True)
ap.add_argument("--n", type=int, default=10)
ap.add_argument("--status", default="Không khớp bài nào (đã tải đủ sâu)")
a = ap.parse_args()

ads = {r["ad_library_id"]: r for r in rd(ADS)}
rows = []
for r in rd(a.final):
    if r["engagement_trang_thai"] != a.status:
        continue
    x = ads[r["ad_library_id"]]
    rows.append((x["start_date"][:10], r["ad_library_id"], x))
rows.sort(key=lambda t: t[0], reverse=True)
pick, seen = [], set()
for s, i, x in rows:
    if x["page_id"] in seen:
        continue
    seen.add(x["page_id"]); pick.append((s, i, x))
    if len(pick) == a.n:
        break

today = dt.date(2026, 11, 20)
out = []
for k, (s, i, x) in enumerate(pick, 1):
    d0 = dt.date.fromisoformat(s)
    cap = " ".join((x["body_text"] or "").split())
    out.append({
        "stt": k,
        "ad_library_id": i,
        "page_name": x["page_name"],
        "ad_bat_dau": s,
        "ad_cu_bao_nhieu_ngay": (today - d0).days,
        "xem_trong_khoang": "%s  ->  %s" % ((d0 - dt.timedelta(days=7)).isoformat(), (d0 + dt.timedelta(days=3)).isoformat()),
        "link_page": "https://www.facebook.com/profile.php?id=%s" % x["page_id"],
        "link_quang_cao": "https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=ALL&id=%s&media_type=all" % i,
        "caption_100_ky_tu_dau": cap[:100],
        "caption_day_du": cap[:600],
        "ket_qua": "",             # dien: co_bai_giong | khong_co_bai | khong_chac
        "link_bai_viet_neu_co": "",
        "like_share_view_neu_co": "",
        "ghi_chu": "",
    })

os.makedirs(OUT, exist_ok=True)
p_csv = os.path.join(OUT, "kiem_tay_dark_post.csv")
try:
    f = open(p_csv, "w", encoding="utf-8-sig", newline="")
except PermissionError:
    p_csv = p_csv.replace(".csv", "_%s.csv" % dt.datetime.now().strftime("%H%M"))
    f = open(p_csv, "w", encoding="utf-8-sig", newline="")
with f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys()), quoting=csv.QUOTE_ALL)
    w.writeheader(); w.writerows(out)

md = ["# Danh sách kiểm tay: ad \"không khớp bài nào\" có thật sự là dark post không?", "",
      "**Mục đích:** hệ thống không tìm thấy bài đăng nào khớp với %d quảng cáo dưới đây dù đã tải ngược tới ≥ 7 ngày trước ngày ad chạy. "
      "Ta *nghi* đó là dark post (quảng cáo tạo trong Ads Manager, không đăng lên tường Page) nhưng **chưa ai xem thật**. "
      "Danh sách này để người mở Facebook kiểm tra." % len(out), "",
      "## Cách kiểm (khoảng 2–3 phút mỗi ad)", "",
      "1. Mở **link quảng cáo** → đọc caption và nhìn ảnh/video của quảng cáo.",
      "2. Mở **link Page** → cuộn dòng thời gian tới khoảng ngày ghi ở cột *xem trong khoảng* (từ 7 ngày trước tới 3 ngày sau ngày ad bắt đầu).",
      "3. Tìm bài có **cùng nội dung** (cùng caption hoặc cùng ảnh/video). Nếu Page nhiều bài, dùng ô tìm trong Page với vài chữ đầu của caption.",
      "4. Điền cột **ket_qua** trong file CSV:",
      "   - `co_bai_giong` — thấy bài giống hệt (→ ghi link bài viết, và like/share/view nếu muốn). Nghĩa là hệ thống **bỏ sót**.",
      "   - `khong_co_bai` — cuộn đủ khoảng ngày mà không thấy bài nào giống. Nghĩa là nhiều khả năng **đúng là dark post**.",
      "   - `khong_chac` — Page bị chặn, không cuộn được tới ngày đó, hoặc nội dung chỉ giống một phần (ghi lý do vào *ghi_chu*).", "",
      "> Chỉ cần xem Page bằng trình duyệt như người dùng bình thường. **Không dùng công cụ tự động** để thu thập từ Facebook.", "",
      "## Danh sách", "", "| # | Page | Ad bắt đầu | Xem trong khoảng | Link Page | Link quảng cáo | Caption (100 ký tự đầu) |", "|---|---|---|---|---|---|---|"]
for r in out:
    md.append("| %d | %s | %s (%d ngày trước) | %s | [Page](%s) | [Ad](%s) | %s |" % (
        r["stt"], r["page_name"].replace("|", "/")[:40], r["ad_bat_dau"], r["ad_cu_bao_nhieu_ngay"], r["xem_trong_khoang"],
        r["link_page"], r["link_quang_cao"], r["caption_100_ky_tu_dau"].replace("|", "/")))
md += ["", "## Sau khi kiểm", "",
       "- Nếu đa số là `khong_co_bai` → giả thuyết dark post đứng vững; ghi nhận trần engagement ≈ 20–25% là giới hạn của Meta.",
       "- Nếu nhiều ca là `co_bai_giong` → thuật toán khớp đang bỏ sót (caption lệch, đăng lại, bài ảnh/carousel...) và cần cải thiện bước khớp trước khi kết luận.",
       "- Gửi lại file CSV đã điền để cập nhật báo cáo.", "",
       "*File CSV: `%s`*" % os.path.basename(p_csv)]
p_md = os.path.join(OUT, "kiem_tay_dark_post.md")
open(p_md, "w", encoding="utf-8").write("\n".join(md))
print("Da tao %d dong:\n  %s\n  %s" % (len(out), p_csv, p_md))
for r in out:
    print("  %2d | %-26s | %s (%3d ngay) | %s" % (r["stt"], r["page_name"][:26], r["ad_bat_dau"], r["ad_cu_bao_nhieu_ngay"], r["xem_trong_khoang"]))
