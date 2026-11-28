# Cong xac minh ID quang cao tren Meta Ad Library (lam THU CONG, khong tu dong hoa trinh duyet).
# Quy trinh:  seed -> add -> (nguoi mo link, dien verify_status trong Excel) -> stats -> chay test_C_ai_filter.py
#   python -X utf8 scripts\verify_tool.py seed            nap 30 ad da doi chieu truoc do (web_id_ok=Y -> ok)
#   python -X utf8 scripts\verify_tool.py add --n 70      them 70 ad ngau nhien chua xac minh vao bang
#   python -X utf8 scripts\verify_tool.py stats           dem theo trang thai, canh bao gia tri sai
# Gia tri verify_status:  ok | not_found_web | removed_suspected | id_mismatch | (de trong = chua xac minh)
import argparse, csv, os, random, sys, time
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, "evidence")
ADS = os.path.join(EV, "B_searchapi", "ads_B_searchapi.csv")
CHK = os.path.join(EV, "B_searchapi", "verify_sample_checked.csv")
REG = os.path.join(EV, "verify_registry.csv")
VALID = {"", "ok", "not_found_web", "removed_suspected", "id_mismatch"}
COLS = ["ad_library_id", "verify_status", "verified_at", "note", "check_url", "page_url", "page_name", "is_active",
        "start_date", "keyword", "caption_80"]
URL = "https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=ALL&id=%s&media_type=all"
PAGE = "https://www.facebook.com/ads/library/?active_status=all&ad_type=all&country=ALL&view_all_page_id=%s&media_type=all"


def read_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_reg():
    return read_csv(REG) if os.path.exists(REG) else []


def save_reg(rows):
    with open(REG, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_ALL, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in COLS})


def row_from_ad(ad, status="", note="", when=""):
    cap = (ad.get("body_text") or "").replace("\r", " ").replace("\n", " ")
    return {"ad_library_id": ad["ad_library_id"], "verify_status": status, "verified_at": when, "note": note,
            "check_url": URL % ad["ad_library_id"], "page_url": PAGE % ad["page_id"], "page_name": ad["page_name"],
            "is_active": ad["is_active"], "start_date": ad["start_date"], "keyword": ad["keyword"], "caption_80": cap[:80]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["seed", "add", "stats"])
    ap.add_argument("--n", type=int, default=70)
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--all-ads", action="store_true", help="khi `add`: lay ca ad bi bo loc ad tieng Khmer loai (mac dinh chi lay ad GIU)")
    a = ap.parse_args()
    ads = {r["ad_library_id"]: r for r in read_csv(ADS)}
    reg = load_reg()
    have = {r["ad_library_id"] for r in reg}

    if a.cmd == "seed":
        n = 0
        for r in read_csv(CHK):
            i = r["ad_library_id"]
            if i in have or i not in ads:
                continue
            ok = (r.get("web_id_ok") or "").strip().upper() == "Y"
            reg.append(row_from_ad(ads[i], "ok" if ok else "not_found_web", "nap tu verify_sample_checked.csv (doi chieu thu cong 18-19/11)", "2026-11-19"))
            n += 1
        save_reg(reg)
        print("Da nap %d ad. Tong registry: %d -> %s" % (n, len(reg), REG))

    elif a.cmd == "add":
        pool = sorted(i for i in ads if i not in have)
        if not a.all_ads:  # chi dua ad GIU sau bo loc ad tieng Khmer vao danh sach can kiem tay (tiet kiem cong nguoi)
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            from kh_filter import kh_status, load_removed_keywords, KEEP
            rk = load_removed_keywords()
            pool = [i for i in pool if kh_status(ads[i], rk)[0] == KEEP]
        random.Random(a.seed).shuffle(pool)
        pick = pool[:a.n]
        reg.extend(row_from_ad(ads[i]) for i in pick)
        save_reg(reg)
        print("Da them %d ad CHUA xac minh. Mo file, voi moi dong bam link o cot check_url roi dien verify_status:\n  %s" % (len(pick), REG))
        print("  ok = tim thay dung ID | not_found_web = khong thay | removed_suspected = tung thay/nghi da go | id_mismatch = ID/Page khac voi file")

    else:
        if not reg:
            sys.exit("Chua co registry. Chay: seed")
        c = Counter((r["verify_status"] or "").strip() for r in reg)
        print("Tong: %d" % len(reg))
        for k in ["ok", "not_found_web", "removed_suspected", "id_mismatch", ""]:
            print("  %-18s %d" % (k or "(chua xac minh)", c.get(k, 0)))
        bad = {k: v for k, v in c.items() if k not in VALID}
        if bad:
            print("CANH BAO gia tri khong hop le (se bi xem la chua ok): %s" % bad)
        done = sum(v for k, v in c.items() if k in VALID and k)
        if done:
            print("Ty le tim thay tren web: %.1f%% (%d/%d da xac minh)" % (100 * c.get("ok", 0) / done, c.get("ok", 0), done))


if __name__ == "__main__":
    main()
