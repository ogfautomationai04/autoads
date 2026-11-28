# Bo loc "ad tieng Khmer" - thay cho viec tin tham so country=KH cua nha cung cap.
#
# Van de: country=KH cua nha cung cap KHONG dam bao ad thuoc thi truong Campuchia (nhieu ad tieng Viet,
# tieng Anh, link shopee.vn van lot vao). Bo loc nay chi dua tren DAU HIEU TRONG CHINH DU LIEU AD:
#   LOAI  drop_removed_keyword  : ad chi tim ra boi tu khoa da bi bo khoi bo chinh (scripts/keywords_removed.csv)
#   LOAI  drop_vn_landing       : landing page co ten mien .vn (gom shopee.vn, s.shopee.vn, ...)
#   LOAI  drop_no_khmer_signal  : khong co BAT KY dau hieu Khmer nao (xem duoi)
#   GIU   keep                  : con lai
# Dau hieu Khmer (chi can 1): chu Khmer (U+1780-17FF, U+19E0-19FF) trong ten Page/caption/CTA; ten mien .kh (.com.kh...);
#   chu Latin Cambodia / Phnom Penh / Siem Reap / Sihanoukville / Battambang; so dien thoai +855.
# Thu tu uu tien khi gan nhan: removed_keyword > vn_landing > no_khmer_signal.
#
# GIOI HAN (can biet): bo loc chi cho biet ad "tieng Khmer / co dau hieu Khmer", KHONG chung minh ad phan phoi tai Campuchia.
# Ad tieng Anh cua nha quang cao Campuchia khong co dau hieu nao o tren se bi loai nham (am tinh gia).
#
# Chay:  python -X utf8 scripts\kh_filter.py          -> evidence\B_searchapi\ads_B_kh_filter.csv + kh_filter_report.txt
# Dung trong script khac:  from kh_filter import kh_status, load_removed_keywords
import csv, os, re, sys
from collections import Counter
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, "evidence")
ADS = os.path.join(EV, "B_searchapi", "ads_B_searchapi.csv")
REMOVED = os.path.join(ROOT, "scripts", "keywords_removed.csv")

KH_SCRIPT = re.compile(r"[ក-៿᧠-᧿]")
KH_LATIN = re.compile(r"\bcambodia\b|\bphnom\s*penh\b|\bsiem\s*reap\b|\bsihanoukville\b|\bbattambang\b|\+\s?855|\b855[\s.-]?\d{2}", re.I)

KEEP, DROP_KW, DROP_VN, DROP_NOSIG = "keep", "drop_removed_keyword", "drop_vn_landing", "drop_no_khmer_signal"


def host_of(url):
    try:
        if not url or url == "N/A":
            return ""
        u = url if "//" in url else "//" + url
        return (urlparse(u).hostname or "").lower()
    except Exception:
        return ""


def load_removed_keywords(path=REMOVED):
    if not os.path.exists(path):
        return set()
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {r["keyword"].strip() for r in csv.DictReader(f) if r.get("keyword")}


def khmer_signals(ad):
    sig = []
    txt = " ".join(str(ad.get(k) or "") for k in ("page_name", "body_text", "cta_text")).replace("N/A", " ")
    if KH_SCRIPT.search(txt):
        sig.append("khmer_script")
    h = host_of(ad.get("link_url"))
    if h.endswith(".kh"):
        sig.append("kh_domain")
    if KH_LATIN.search(txt):
        sig.append("latin_cambodia_or_855")
    return sig


def kh_status(ad, removed=None):
    """-> (status, signals_list, link_host). `ad` la 1 dong cua ads_B_searchapi.csv."""
    removed = load_removed_keywords() if removed is None else removed
    kws = {k.strip() for k in str(ad.get("keyword") or "").split("|") if k.strip()}
    h = host_of(ad.get("link_url"))
    sig = khmer_signals(ad)
    if removed and kws and kws <= removed:
        return DROP_KW, sig, h
    if h.endswith(".vn"):
        return DROP_VN, sig, h
    if not sig:
        return DROP_NOSIG, sig, h
    return KEEP, sig, h


def main():
    with open(ADS, encoding="utf-8-sig", newline="") as f:
        ads = list(csv.DictReader(f))
    removed = load_removed_keywords()
    rows, c = [], Counter()
    overlap = Counter()
    for a in ads:
        st, sig, h = kh_status(a, removed)
        rows.append({"ad_library_id": a["ad_library_id"], "kh_filter": st, "kh_signals": "|".join(sig), "link_host": h,
                     "page_name": a["page_name"], "keyword": a["keyword"]})
        c[st] += 1
        kws = {k.strip() for k in a["keyword"].split("|") if k.strip()}
        overlap["chi_tim_boi_tu_khoa_da_bo"] += bool(removed and kws and kws <= removed)
        overlap["landing_.vn"] += h.endswith(".vn")
        overlap["khong_co_dau_hieu_khmer"] += (not sig)
        overlap["landing_.vn_va_co_chu_Khmer"] += (h.endswith(".vn") and "khmer_script" in sig)
        overlap["chi_co_dau_hieu_Latin(khong_chu_Khmer)"] += (bool(sig) and "khmer_script" not in sig)
    out = os.path.join(EV, "B_searchapi", "ads_B_kh_filter.csv")
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), quoting=csv.QUOTE_ALL)
        w.writeheader(); w.writerows(rows)
    L = ["=== BO LOC AD TIENG KHMER ===",
         "Tong ad: %d | Tu khoa da bo: %s" % (len(ads), ", ".join(sorted(removed)) or "(khong)"),
         "GIU: %d (%.1f%%)" % (c[KEEP], 100 * c[KEEP] / len(ads))]
    for k in (DROP_KW, DROP_VN, DROP_NOSIG):
        L.append("LOAI %-24s %d" % (k, c[k]))
    L.append("")
    L.append("Dem khong loai tru nhau (mot ad co the thuoc nhieu dong):")
    for k, v in overlap.items():
        L.append("  %-42s %d" % (k, v))
    kept = [r for r in rows if r["kh_filter"] == KEEP]
    L.append("")
    L.append("Trong %d ad GIU - dau hieu: " % len(kept) + ", ".join("%s=%d" % kv for kv in Counter(r["kh_signals"] for r in kept).most_common()))
    L.append("File: " + out)
    txt = "\n".join(L)
    open(os.path.join(EV, "B_searchapi", "kh_filter_report.txt"), "w", encoding="utf-8").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
