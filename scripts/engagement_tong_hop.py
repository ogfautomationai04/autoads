# -*- coding: utf-8 -*-
"""Gop MOI ket qua engagement da co -> evidence/E_engagement/engagement_tong_hop.csv (1 dong / ad).

Nguon (sau ghi de truoc):
  1. RESULT_DEEPSEEK.csv                         ket qua POC 19-20/11 (like/share/view + trang thai)
  2. evidence/E_engagement/matches_*_RECOMPUTED.csv ghi tu --tu-ngay tro di (lan chay moi, vd 25/11)
Ad trong kho ma chua kiem: ghi ly do (vd ad > 180 ngay).
Chay:  python scripts/engagement_tong_hop.py --tu-ngay 2026-11-25
"""
import argparse, csv, datetime as dt, glob, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, "evidence", "E_engagement")
OUT = os.path.join(EV, "engagement_tong_hop.csv")
KHO = os.path.join(ROOT, "n8n", "output", "kho", "ads_master.json")
GHI_CHU_SO = "Số của BÀI VIẾT trên Page (organic + mọi ad dùng chung bài), KHÔNG phải riêng ad"


def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def tu_ket_luan(k):
    if k == "KHOP":
        return "Có", GHI_CHU_SO
    if k.startswith("KHONG KHOP"):
        return "Không khớp bài nào", "Đã tải bài trên Page đủ sâu nhưng không có bài trùng nội dung → nghi dark post (chưa kiểm chứng)"
    if k.startswith("KHONG DOC DUOC"):
        return "Không đọc được", "Page riêng tư, API không trả bài (không phải dark post)"
    return "Chưa kết luận", "Bài tải về chưa lùi tới ngày ad chạy (giới hạn credit) hoặc caption quá ngắn"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tu-ngay", default="2026-11-25", help="lay matches_*_RECOMPUTED.csv ghi tu ngay nay")
    ap.add_argument("--max-age-days", type=int, default=180, help="nguong tuoi ad da dung khi chon ad de chay")
    a = ap.parse_args()
    res = {}

    # 1. POC 19-20/11
    for r in read(os.path.join(ROOT, "RESULT_DEEPSEEK.csv")):
        st = r.get("engagement_co_du_lieu", "")
        if not st or st == "Chưa kiểm":
            continue
        if st == "Có":
            ts, note = "Có", GHI_CHU_SO
        elif st.startswith("Không"):
            ts, note = "Không khớp bài nào", r.get("engagement_ghi_chu", "")
        elif st.startswith("Chưa đọc"):
            ts, note = "Không đọc được", r.get("engagement_ghi_chu", "")
        else:
            ts, note = st, r.get("engagement_ghi_chu", "")
        res[r["ad_library_id"]] = {"engagement_trang_thai": ts, "like": r.get("like", ""), "share": r.get("share", ""),
                                   "view": r.get("view", ""), "bai_viet_url": r.get("bai_viet_url", ""),
                                   "engagement_ghi_chu": note, "engagement_kiem_dot": "POC 19-20/11"}

    # 2. Lan chay moi
    t0 = dt.datetime.fromisoformat(a.tu_ngay).timestamp()
    files = sorted((f for f in glob.glob(os.path.join(EV, "matches_*_RECOMPUTED.csv")) if os.path.getmtime(f) >= t0),
                   key=os.path.getmtime)
    for f in files:
        for r in read(f):
            ts, note = tu_ket_luan(r["ket_luan"])
            got = ts == "Có"
            res[r["ad_library_id"]] = {"engagement_trang_thai": ts, "like": r["like_count"] if got else "",
                                       "share": r["share_count"] if got else "", "view": r["view_count"] if got else "",
                                       "bai_viet_url": r["post_url"] if got else "", "engagement_ghi_chu": note,
                                       "engagement_kiem_dot": os.path.basename(f)[8:19]}

    # 3. Ad trong kho chua kiem: ghi ly do
    d = json.load(open(KHO, encoding="utf-8"))
    o = d[0] if isinstance(d, list) else d
    today = dt.date.today()
    for ad in o["ads"]:
        i = ad["ad_library_id"]
        if i in res:
            continue
        giu = ad.get("category") in ("my_pham", "tpcn") and ad.get("ai_relevance") != "irrelevant"
        try:
            tuoi = (today - dt.date.fromisoformat(str(ad.get("start_date"))[:10])).days
        except Exception:
            tuoi = None
        if not giu:
            note = "Không kiểm: ad không thuộc mỹ phẩm / TPCN"
        elif tuoi is not None and tuoi > a.max_age_days:
            note = "Chưa kiểm: ad chạy > %d ngày, bài gốc nằm quá sâu trên Page (tốn nhiều credit)" % a.max_age_days
        else:
            note = "Chưa kiểm"
        res[i] = {"engagement_trang_thai": "Chưa kiểm", "like": "", "share": "", "view": "", "bai_viet_url": "",
                  "engagement_ghi_chu": note, "engagement_kiem_dot": ""}

    cols = ["ad_library_id", "engagement_trang_thai", "like", "share", "view", "bai_viet_url", "engagement_ghi_chu", "engagement_kiem_dot"]
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, quoting=csv.QUOTE_ALL)
        w.writeheader()
        for i, v in res.items():
            w.writerow(dict(v, ad_library_id=i))
    from collections import Counter
    kho_ids = {ad["ad_library_id"] for ad in o["ads"]}
    giu_ids = {ad["ad_library_id"] for ad in o["ads"] if ad.get("category") in ("my_pham", "tpcn") and ad.get("ai_relevance") != "irrelevant"}
    print("Nguon moi:", [os.path.basename(f) for f in files])
    print("Trong 261 ad MP/TPCN:", dict(Counter(res[i]["engagement_trang_thai"] for i in giu_ids)))
    print("Trong kho %d ad:" % len(kho_ids), dict(Counter(res[i]["engagement_trang_thai"] for i in kho_ids)))
    print("Ghi:", OUT)


if __name__ == "__main__":
    main()
