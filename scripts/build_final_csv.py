# Gop ket qua thanh MOT file CSV cuoi: ads + AI + engagement.
# Chay: python -X utf8 scripts/build_final_csv.py
# Doc tu evidence/ (khong goi API, khong ton credit).
import csv, glob, json, os, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, "evidence")
ADS = os.path.join(EV, "B_searchapi", "ads_B_searchapi.csv")
OUT = os.path.join(ROOT, "RESULT_DEEPSEEK.csv")

BIZ_GROUP = {
    "collagen": "Collagen", "serum": "Serum", "skincare": "Skincare",
    "lam_trang_da": "Làm trắng da", "tri_mun": "Trị mụn", "chong_lao_hoa": "Chống lão hoá",
    "cham_soc_toc": "Chăm sóc tóc", "cham_soc_co_the": "Chăm sóc cơ thể",
    "vitamin": "Vitamin", "probiotic": "Probiotic", "tieu_hoa": "Tiêu hoá",
    "xuong_khop": "Xương khớp", "giam_can": "Giảm cân", "thiet_bi_lam_dep": "Thiết bị làm đẹp",
    "nuoc_hoa": "Nước hoa", "khac": "Khác",
}
CAT = {"my_pham": "Mỹ phẩm", "tpcn": "TPCN", "khac": "Khác"}
REL = {"relevant": "Đúng ngành", "borderline": "Cận biên", "irrelevant": "Không liên quan"}


def rd(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def newest(pattern, key="ad_library_id"):
    fs = sorted(glob.glob(pattern))
    return fs[-1] if fs else None


def main():
    ads = rd(ADS)

    # --- AI: lay file moi nhat ---
    ai_file = newest(os.path.join(EV, "C_ai_filter", "results_deepseek_*final*.csv")) or newest(os.path.join(EV, "C_ai_filter", "results_deepseek_*.csv"))
    if not ai_file:
        sys.exit("Khong tim thay file ket qua AI trong evidence/C_ai_filter/")
    ai = {r["ad_library_id"]: r for r in rd(ai_file)}

    # --- engagement: TINH LAI TU RAW JSON, khong doc CSV cu ---
    # Ly do: cac file matches_*.csv som duoc ghi truoc khi sua ten field (Apify dung
    # likes/comments/shares, khong phai likeCount/commentCount) -> cot engagement bi rong
    # du du lieu van co trong raw. Tinh lai tu raw la nguon dang tin nhat.
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import importlib.util
    _s = importlib.util.spec_from_file_location("engE", os.path.join(ROOT, "scripts", "test_E_engagement.py"))
    eng_mod = importlib.util.module_from_spec(_s)
    _s.loader.exec_module(eng_mod)

    posts_by = defaultdict(list)
    for f in glob.glob(os.path.join(EV, "E2_apify", "raw", "*page_*.json")):
        pid = os.path.basename(f).split("_page_")[1].replace(".json", "")
        try:
            posts_by[pid].extend(json.load(open(f, encoding="utf-8")))
        except Exception:
            pass

    # chi tinh cho cac ad da tung duoc thu (co trong matches_*.csv), tranh chay lai toan bo
    tried = set()
    for p in sorted(glob.glob(os.path.join(EV, "E2_apify", "matches_*.csv"))):
        for r in rd(p):
            if not r["ad_library_id"].startswith("("):
                tried.add(r["ad_library_id"])

    eng = {}
    for a in ads:
        i = a["ad_library_id"]
        if i not in tried:
            continue
        posts = posts_by.get(a["page_id"], [])
        if not posts:
            continue
        p, score, kind = eng_mod.best_match(a["body_text"], posts, 0.5)
        eng[i] = {
            "match": kind, "score": score, "post_url": (p or {}).get("url", ""),
            "like_count": (p or {}).get("likes", ""),
            "share_count": (p or {}).get("shares", ""),
            "view_count": (p or {}).get("viewsCount", (p or {}).get("videoPostViewCount", "")),
        }

    # --- bo sung ket qua ScrapeCreators (E_engagement, ad moi <= 45 ngay) tu file RECOMPUTED moi nhat ---
    # Truoc day chi doc raw cua Apify nen BO SOT cac ad khop bang ScrapeCreators (RESULT_DEEPSEEK.csv dem 12, thuc te 18).
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    from page_status import private_pages
    priv_pages = private_pages()
    recs = sorted(glob.glob(os.path.join(EV, "E_engagement", "matches_*_RECOMPUTED.csv")))
    for rf in recs:  # TAT CA cac file RECOMPUTED (moi lan chay ra 1 file rieng cho tap ad khac nhau), khong chi file moi nhat
        for r in rd(rf):
            i = r["ad_library_id"]
            if r["ket_luan"] == "KHOP" and i not in eng:
                tried.add(i)
                eng[i] = {"match": "contained", "score": 1.0, "post_url": r.get("post_url", ""),
                          "like_count": r.get("like_count", ""), "share_count": r.get("share_count", ""),
                          "view_count": r.get("view_count", "")}
            elif r["ket_luan"].startswith("KHONG KHOP"):
                tried.add(i)

    # --- kiem ID ---
    ver = {}
    reg = os.path.join(EV, "verify_registry.csv")
    if os.path.exists(reg):
        for r in rd(reg):
            v = (r.get("verify_status") or "").strip().lower()
            if v:
                ver[r["ad_library_id"]] = v

    cols = [
        "ad_library_id", "ad_url", "page_id", "page_name", "noi_dung_quang_cao", "like", "share", "view",  # like/share/view ngay sau caption
    "keyword", "media_type",
        "start_date", "is_active", "platforms", "cta_type", "link_url",
        "phan_loai_AI", "nganh", "nhom_san_pham", "nhan_noi_dung", "is_b2b",
        "ngon_ngu", "do_tin_cay_AI", "ly_do_AI", "text_quality",
        "trang_thai_ID", "loc_ad_tieng_khmer", "dau_hieu_khmer", "engagement_co_du_lieu",
        "bai_viet_url", "engagement_ghi_chu",
    ]

    # --- bo loc ad tieng Khmer (xem scripts/kh_filter.py): chi GAN NHAN, khong xoa dong ---
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    from kh_filter import kh_status, load_removed_keywords
    rk = load_removed_keywords()

    rows = []
    for a in ads:
        i = a["ad_library_id"]
        A = ai.get(i, {})
        kh_st, kh_sig, _h = kh_status(a, rk)
        E = eng.get(i)
        has = E and E.get("match") in ("contained", "lcs")
        rows.append({
            "ad_library_id": i,
            "ad_url": a["ad_url"],
            "page_id": a["page_id"],
            "page_name": a["page_name"],
            "keyword": a["keyword"],
            "media_type": a["media_type"],
            "start_date": a["start_date"],
            "is_active": a["is_active"],
            "platforms": a["platforms"],
            "cta_type": a["cta_type"],
            "link_url": a["link_url"],
            "phan_loai_AI": REL.get(A.get("ai_relevance"), "N/A"),
            "nganh": CAT.get(A.get("category"), "N/A"),
            "nhom_san_pham": BIZ_GROUP.get(A.get("product_group"), A.get("product_group") or "N/A"),
            "nhan_noi_dung": A.get("content_label") or "N/A",
            "is_b2b": A.get("is_b2b") or "",
            "ngon_ngu": A.get("language") or "",
            "do_tin_cay_AI": A.get("confidence") or "",
            "ly_do_AI": A.get("reason") or "",
            "text_quality": A.get("text_quality") or "",
            "trang_thai_ID": ver.get(i, "chua_xac_minh"),
            "loc_ad_tieng_khmer": kh_st,  # keep | drop_removed_keyword | drop_vn_landing | drop_no_khmer_signal
            "dau_hieu_khmer": "|".join(kh_sig) or "N/A",
            # BA trang thai, KHONG duoc gop "chua thu" voi "da thu va khong khop".
            # Truoc day gop ca hai thanh "Khong (dark post)" -> 677 ad chua he duoc kiem
            # bi gan mot ket luan chua co can cu. Day la loi nghiem trong (khang dinh
            # dieu chua kiem chung), da sua 20/11.
            "engagement_co_du_lieu": (
                "Có" if has
                else ("Không (đã thử, không khớp bài nào)" if i in tried
                      else ("Chưa đọc được (Page riêng tư)" if a["page_id"] in priv_pages
                            else "Chưa kiểm"))
            ),
            "like": E.get("like_count", "") if has else "",
            "share": E.get("share_count", "") if has else "",
            "view": E.get("view_count", "") if has else "",
            "bai_viet_url": E.get("post_url", "") if has else "",
            "engagement_ghi_chu": (
                "Số của BÀI VIẾT (gồm organic + mọi ad dùng chung bài), KHÔNG phải riêng ad"
                if has else ("Đã tải bài trên Page nhưng không khớp được ad -> nghi dark post (CHƯA kiểm chứng)"
                             if i in tried else ("Page riêng tư (đã thăm dò), API không trả bài — KHÔNG phải dark post"
                                                 if a["page_id"] in priv_pages else "Chưa chạy kiểm tra engagement cho ad này"))
            ),
            "noi_dung_quang_cao": (a["body_text"] or "").replace("\r", " ").replace("\n", " "),
        })

    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(rows)

    n_ai = sum(1 for r in rows if r["phan_loai_AI"] != "N/A")
    n_eng = sum(1 for r in rows if r["engagement_co_du_lieu"] == "Có")
    n_tried = sum(1 for r in rows if r["engagement_co_du_lieu"].startswith("Không"))
    n_untested = sum(1 for r in rows if r["engagement_co_du_lieu"] == "Chưa kiểm")
    print("Da ghi: %s" % OUT)
    print("  Tong ad            : %d" % len(rows))
    print("  Co phan loai AI    : %d" % n_ai)
    print("  Co engagement      : %d (%.0f%%)" % (n_eng, 100.0 * n_eng / max(len(rows), 1)))
    print("  Da thu, khong khop : %d" % n_tried)
    print("  Chua kiem          : %d" % n_untested)
    print("  Nguon AI           : %s" % os.path.basename(ai_file))
    print("  Nguon engagement   : raw/*page_*.json (tinh lai, %d Page co bai)" % len(posts_by))


if __name__ == "__main__":
    main()
