# Tham do Page RIENG TU truoc khi tai bai / chay Apify (loc tu dau).
#
# Co so: ScrapeCreators /v1/facebook/profile/posts tra {"isPrivate": true, "message": "Profile is private"} voi
# credits_charged = 0 (MIEN PHI) cho Page rieng tu. Page cong khai ton 1 credit nhung tra luon 3 bai moi nhat (khong bo phi:
# luu vao raw/page_<id>_probe.json). Khong doan duoc Page rieng tu tu du lieu ad (da thu: loai Page, so like khong phan biet).
#
# Chay:  python -X utf8 scripts\probe_private_pages.py --ad-ids-file <csv co cot ad_library_id> --dry
#        python -X utf8 scripts\probe_private_pages.py --ad-ids-file <csv> --max-credits 80
#   --page-ids         danh sach page_id (phay) thay cho --ad-ids-file
#   --max-credits      tran credit cho lan tham do (mac dinh 80)
#   --recheck-days N   Page da tham do trong N ngay gan day thi bo qua (mac dinh 7) de khong ton credit lap lai
#   --key-file         mac dinh ~/.scrapecreators_key (KHONG in/luu key)
# Ket qua: evidence/E_engagement/page_status.csv (page_id, page_name, status = private|public|public_khong_co_bai|loi, ...)
import argparse, csv, datetime as dt, json, os, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from page_status import PATH, load_status  # noqa: E402

ADS = os.path.join(ROOT, "evidence", "B_searchapi", "ads_B_searchapi.csv")
RAW = os.path.join(ROOT, "evidence", "E_engagement", "raw")
BASE = "https://api.scrapecreators.com/v1/facebook/profile/posts"
COLS = ["page_id", "page_name", "status", "http", "credits_charged", "n_ads", "checked_at", "note"]


def read_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def fetch(key, pid):
    # DUNG 'url', KHONG dung 'pageId' (pageId tra posts=[] + success=true, van tinh credit - loi da gap)
    q = urllib.parse.urlencode({"url": "https://www.facebook.com/profile.php?id=%s" % pid})
    req = urllib.request.Request(BASE + "?" + q, headers={"x-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(txt)
        except Exception:
            return e.code, {"_raw": txt[:200]}
    except Exception as e:
        return 0, {"_error": str(e)[:200]}


def classify(st, d):
    if d.get("isPrivate") or d.get("account_status") == "private":
        return "private"
    if st != 200 or not d.get("success", False):
        return "loi"
    return "public" if (d.get("posts") or []) else "public_khong_co_bai"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad-ids-file", default="")
    ap.add_argument("--page-ids", default="")
    ap.add_argument("--max-credits", type=int, default=80)
    ap.add_argument("--recheck-days", type=int, default=7)
    ap.add_argument("--key-file", default="~/.scrapecreators_key")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    ads = read_csv(ADS)
    pages, n_ads, names = [], {}, {}
    if a.page_ids:
        pages = [x.strip() for x in a.page_ids.split(",") if x.strip()]
        for r in ads:
            if r["page_id"] in pages:
                n_ads[r["page_id"]] = n_ads.get(r["page_id"], 0) + 1
                names[r["page_id"]] = r["page_name"]
    elif a.ad_ids_file:
        want = {r["ad_library_id"] for r in read_csv(a.ad_ids_file)}
        for r in ads:
            if r["ad_library_id"] in want:
                if r["page_id"] not in n_ads:
                    pages.append(r["page_id"])
                n_ads[r["page_id"]] = n_ads.get(r["page_id"], 0) + 1
                names[r["page_id"]] = r["page_name"]
    else:
        sys.exit("Can --ad-ids-file hoac --page-ids")

    known = load_status()
    cutoff = dt.datetime.now() - dt.timedelta(days=a.recheck_days)
    todo = []
    for p in pages:
        k = known.get(p)
        if k and k.get("status") in ("private", "public", "public_khong_co_bai"):
            try:
                if dt.datetime.fromisoformat(k["checked_at"]) >= cutoff:
                    continue
            except Exception:
                pass
        todo.append(p)
    print("Page can tham do: %d (bo qua %d Page da tham do trong %d ngay). Chi phi toi da %d credit (Page rieng tu mien phi)."
          % (len(todo), len(pages) - len(todo), a.recheck_days, len(todo)))
    if a.dry:
        for p in todo[:20]:
            print("  %s | %s | %d ad" % (p, names.get(p, "")[:28], n_ads.get(p, 0)))
        return

    kp = os.path.expandvars(os.path.expanduser(a.key_file))
    if not os.path.exists(kp):
        sys.exit("Khong doc duoc --key-file: %s" % kp)
    key = open(kp, encoding="utf-8").read().strip()
    os.makedirs(RAW, exist_ok=True)

    rows = dict(known)
    spent, credit_left = 0, ""
    for i, p in enumerate(todo, 1):
        if a.max_credits and spent >= a.max_credits:
            print("Cham tran credit %d, dung." % a.max_credits)
            break
        st, d = fetch(key, p)
        status = classify(st, d)
        ch = d.get("credits_charged", "")
        try:
            spent += int(ch or 0)
        except Exception:
            pass
        credit_left = d.get("credits_remaining", credit_left)
        with open(os.path.join(RAW, "page_%s_probe.json" % p), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        rows[p] = {"page_id": p, "page_name": names.get(p, ""), "status": status, "http": st, "credits_charged": ch,
                   "n_ads": n_ads.get(p, 0), "checked_at": dt.datetime.now().isoformat(timespec="seconds"),
                   "note": (d.get("message") or d.get("error") or "")[:80]}
        print("[%02d/%d] %-18s %-22s -> %-20s credit=%s" % (i, len(todo), p, names.get(p, "")[:22], status, ch), flush=True)
        time.sleep(0.4)

    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    with open(PATH, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_ALL, restval="")
        w.writeheader()
        w.writerows(rows.values())
    from collections import Counter
    c = Counter(rows[p]["status"] for p in pages if p in rows)
    ads_priv = sum(n_ads.get(p, 0) for p in pages if rows.get(p, {}).get("status") == "private")
    print("\nTrang thai %d Page: %s | ad thuoc Page rieng tu: %d/%d" % (len(pages), dict(c), ads_priv, sum(n_ads.values())))
    print("Credit da tinh lan nay: %s | credit con lai: %s | File: %s" % (spent, credit_left, PATH))


if __name__ == "__main__":
    main()
