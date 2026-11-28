# Dung lai ket qua engagement TU CAC FILE RAW da tai (KHONG goi API, KHONG ton credit).
# Dung khi lan chay test_E_engagement.py bi dung giua chung (vd loi ghi CSV) nhung raw/*.json da co du bai.
#   python -X utf8 scripts\recompute_E_from_raw.py --ad-ids-file <csv co cot ad_library_id> --since-mtime "2026-11-20 09:00" --max-age-days 45
# Quy tac KET LUAN (de khong lap lai loi 'chua tai du sau ma ket luan dark post'):
#   - match contained/lcs                -> KHOP (doc like/comment/share/view cua bai)
#   - Page rieng tu                      -> KHONG DOC DUOC (khong phai dark post)
#   - khong khop nhung bai cu nhat da som hon ngay bat dau ad >= margin ngay (hoac het bai) -> KHONG KHOP (nghi dark post)
#   - khong khop va bai tai ve CHUA lui toi ngay ad                -> CHUA DU SAU (chua ket luan)
import argparse, csv, datetime as dt, glob, importlib.util, json, os, re, sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, "evidence")
RAW = os.path.join(EV, "E_engagement", "raw")
OUT = os.path.join(EV, "E_engagement")
spec = importlib.util.spec_from_file_location("engE", os.path.join(ROOT, "scripts", "test_E_engagement.py"))
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad-ids-file", required=True)
    ap.add_argument("--since-mtime", required=True, help="chi lay raw ghi sau thoi diem nay, dang 'YYYY-MM-DD HH:MM'")
    ap.add_argument("--max-age-days", type=int, default=0)
    ap.add_argument("--margin-days", type=int, default=7)
    ap.add_argument("--min-cov", type=float, default=0.5)
    ap.add_argument("--merge-into", default="",
                    help="CSV danh sach ad (vd results_*_filtered.csv): ghi them file *_engagement.csv co cot engagement; ad chua kiem ghi 'Chua kiem'")
    a = ap.parse_args()

    t0 = dt.datetime.strptime(a.since_mtime, "%Y-%m-%d %H:%M").timestamp()
    want = {r["ad_library_id"] for r in E.read_csv(a.ad_ids_file)}
    ads = [r for r in E.read_csv(E.ADS) if r["ad_library_id"] in want and r["start_date"] != "N/A" and r["body_text"] != "N/A"]
    if a.max_age_days:
        cutoff = (dt.date.today() - dt.timedelta(days=a.max_age_days)).isoformat()
        ads = [r for r in ads if r["start_date"][:10] >= cutoff]
    pages = {r["page_id"] for r in ads}

    posts_by, private, credit_last, files = defaultdict(list), set(), "", 0
    seq = []
    for f in glob.glob(os.path.join(RAW, "page_*_p*.json")):
        if os.path.getmtime(f) < t0:
            continue
        m = re.match(r"page_(\d+)_p(\d+)\.json", os.path.basename(f))
        if not m or m.group(1) not in pages:
            continue
        seq.append((int(m.group(2)), m.group(1), f))
    for n, pid, f in sorted(seq):
        d = json.load(open(f, encoding="utf-8"))
        files += 1
        credit_last = d.get("credits_remaining", credit_last)
        if d.get("isPrivate") or d.get("account_status") == "private":
            private.add(pid)
        posts_by[pid] += d.get("posts") or []

    rows = []
    for r in ads:
        pid = r["page_id"]
        posts = posts_by.get(pid, [])
        start_ts = int(dt.datetime.strptime(r["start_date"][:10], "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp())
        ts = [int(p["publishTime"]) for p in posts if str(p.get("publishTime") or "").isdigit()]
        oldest = min(ts) if ts else None
        p, score, kind = E.best_match(r["body_text"], posts, a.min_cov)
        if pid in private and not posts:
            verdict, kind = "KHONG DOC DUOC (Page rieng tu)", "khong_doc_duoc_page_rieng_tu"
        elif kind in ("contained", "lcs"):
            verdict = "KHOP"
        elif kind == "ad_text_qua_ngan":
            verdict = "CHUA KET LUAN (caption qua ngan)"
        elif oldest is not None and oldest < start_ts - a.margin_days * 86400:
            verdict = "KHONG KHOP (da tai du sau) - nghi dark post"
        else:
            verdict = "CHUA DU SAU (bai tai ve chua lui toi ngay ad) - chua ket luan"
        rows.append({
            "ad_library_id": r["ad_library_id"], "page_id": pid, "page_name": r["page_name"], "ad_start_date": r["start_date"][:10],
            "posts_loaded": len(posts), "posts_oldest": dt.datetime.fromtimestamp(oldest, dt.timezone.utc).strftime("%Y-%m-%d") if oldest else "",
            "match": kind, "score": round(score, 3), "ket_luan": verdict,
            "post_url": (p or {}).get("url", ""), "post_publish": (p or {}).get("creation_time", ""),
            "like_count": (p or {}).get("reactionCount", ""),
            "share_count": (p or {}).get("share_count", ""), "view_count": (p or {}).get("videoViewCount", ""),
            "ad_caption_70": E.norm(r["body_text"], 70), "post_text_70": E.norm((p or {}).get("text"), 70),
        })

    tag = dt.datetime.now().strftime("%m%d_%H%M%S")  # co giay: tranh ghi de khi chay 2 lan trong cung 1 phut
    path = os.path.join(OUT, "matches_%s_RECOMPUTED.csv" % tag)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), quoting=csv.QUOTE_ALL)
        w.writeheader(); w.writerows(rows)

    if a.merge_into:
        by_id = {x["ad_library_id"]: x for x in rows}
        def status(x):
            if x is None:
                return "Chưa kiểm", "Chưa chạy kiểm tra engagement cho ad này (ad cũ hơn mức tuổi đã chọn hoặc ngoài mẫu)"
            k = x["ket_luan"]
            if k == "KHOP":
                return "Có", "Số của BÀI VIẾT (organic + mọi ad dùng chung bài), KHÔNG phải riêng ad"
            if k.startswith("KHONG KHOP"):
                return "Không khớp bài nào (đã tải đủ sâu)", "Nghi dark post (chưa chắc chắn); không có số để đọc"
            if k.startswith("KHONG DOC DUOC"):
                return "Chưa đọc được", "Page ở chế độ riêng tư, API không trả bài — KHÔNG phải dark post"
            return "Chưa kết luận", "Bài tải về chưa lùi tới ngày ad chạy hoặc lỗi API giữa chừng — chưa biết có bài gốc hay không"
        src = E.read_csv(a.merge_into)
        base = list(src[0].keys())
        extra = ["engagement_trang_thai", "like", "share", "view", "bai_viet_url", "engagement_ghi_chu"]  # bo comment theo yeu cau 20/11
        # Thu tu cot: like / share / view nam NGAY SAU cot caption (theo yeu cau 20/11), cac cot engagement con lai o cuoi
        rest = [c for c in base if c not in extra]
        at = rest.index("caption") + 1 if "caption" in rest else len(rest)
        order = rest[:at] + ["like", "share", "view"] + rest[at:] + ["engagement_trang_thai", "bai_viet_url", "engagement_ghi_chu"]
        outp = os.path.splitext(a.merge_into)[0] + "_engagement.csv"
        with open(outp, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=order, quoting=csv.QUOTE_ALL)
            w.writeheader()
            for s in src:
                x = by_id.get(s["ad_library_id"])
                st, note = status(x)
                got = x is not None and x["ket_luan"] == "KHOP"
                w.writerow(dict(s, engagement_trang_thai=st, like=x["like_count"] if got else "",
                                share=x["share_count"] if got else "", view=x["view_count"] if got else "",
                                bai_viet_url=x["post_url"] if got else "", engagement_ghi_chu=note))
        cnt = Counter(status(by_id.get(s["ad_library_id"]))[0] for s in src)
        print("Da ghi %s | %s" % (outp, ", ".join("%s=%d" % kv for kv in cnt.most_common())))

    c = Counter(x["ket_luan"].split(" (")[0].split(" - ")[0] for x in rows)
    L = ["=== TEST E (dung lai tu raw, khong goi API) - %s ===" % dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
         "Ad: %d tren %d Page | file raw dung: %d | credit con lai (response cuoi): %s" % (len(rows), len(pages), files, credit_last), ""]
    for k, v in c.most_common():
        L.append("  %-34s %d" % (k, v))
    kh = [x for x in rows if x["ket_luan"] == "KHOP"]
    L.append("")
    L.append("KHOP: %d/%d ad = %.0f%%. Tren ad DA KIEM DUOC (khop + khong khop du sau): %d/%d = %.0f%%"
             % (len(kh), len(rows), 100 * len(kh) / max(1, len(rows)), len(kh),
                len(kh) + sum(1 for x in rows if x["ket_luan"].startswith("KHONG KHOP")),
                100 * len(kh) / max(1, len(kh) + sum(1 for x in rows if x["ket_luan"].startswith("KHONG KHOP")))))
    for f in ("like_count", "share_count", "view_count"):
        vals = [int(x[f]) for x in kh if str(x[f]).isdigit()]
        L.append("  %-14s co du lieu %d/%d%s" % (f, len(vals), len(kh), (" | trung vi %d | min %d | max %d" % (sorted(vals)[len(vals) // 2], min(vals), max(vals))) if vals else ""))
    L += ["", "LUU Y: so lieu la cua BAI VIET (organic + moi ad dung chung bai), KHONG phai rieng tung ad. 'CHUA DU SAU' va 'KHONG DOC DUOC' KHONG phai dark post.",
          "File: " + path]
    txt = "\n".join(L)
    open(os.path.join(OUT, "summary_%s_RECOMPUTED.txt" % tag), "w", encoding="utf-8").write(txt)
    print(txt)
    print()
    for x in rows:
        print("%-18s %-26s %-12s oldest=%-10s posts=%-3s %s" % (x["ad_library_id"], x["page_name"][:26], x["ad_start_date"], x["posts_oldest"], x["posts_loaded"], x["ket_luan"][:48]))


if __name__ == "__main__":
    main()
