# Test nha cung cap thu hai (ScrapeCreators) lam nguon DOI CHIEU cho verify: tra cuu tung ad THEO ID.
# Endpoint: GET https://api.scrapecreators.com/v1/facebook/adLibrary/ad?id=<ID>   (1 credit / request, header x-api-key)
# Chay:   python -X utf8 E:\DASDSDSD\PO\scripts\test_D_scrapecreators.py            (mac dinh: cac ad verify_status=ok + 3 ID gia lam doi chung)
#   --dry         chi in danh sach ID se goi, khong goi API
#   --max N       tran so request (mac dinh 40; tai khoan thu co 100 credit mien phi)
#   --neg N       so ID gia (doi chung am) de xem API tra ve gi khi ad khong ton tai (mac dinh 3)
#   --all-ids     lay ID tu ads_B_searchapi.csv thay vi registry (can --n)
# Key nhap luc chay (an), chi gui toi api.scrapecreators.com, KHONG luu vao file/log.
# Luu y: day la BEN THU BA tu thu thap tu Meta -> ket qua chi cho biet "2 nha cung cap dong y", KHONG thay the doi chieu web.
import argparse, csv, getpass, json, os, random, re, sys, time, urllib.request, urllib.error
from collections import Counter
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, "evidence")
ADS = os.path.join(EV, "B_searchapi", "ads_B_searchapi.csv")
REG = os.path.join(EV, "verify_registry.csv")
OUT = os.path.join(EV, "D_scrapecreators")
RAW = os.path.join(OUT, "raw")
BASE = "https://api.scrapecreators.com/v1/facebook/adLibrary/ad"


def read_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def day(v):
    """-> 'YYYY-MM-DD' tu unix timestamp hoac chuoi ISO; None neu khong co."""
    if v in (None, "", "N/A"):
        return None
    s = str(v)
    if re.fullmatch(r"\d{9,11}", s):
        return datetime.fromtimestamp(int(s), tz=timezone.utc).strftime("%Y-%m-%d")
    return s[:10]


def day_diff(a, b):
    try:
        return abs((datetime.strptime(a, "%Y-%m-%d") - datetime.strptime(b, "%Y-%m-%d")).days)
    except Exception:
        return None


def body_of(snap):
    b = (snap or {}).get("body")
    if isinstance(b, dict):
        return b.get("text") or ""
    if isinstance(b, str):
        return b
    cards = (snap or {}).get("cards") or []
    return (cards[0].get("body") or "") if cards else ""


def lang_guess(ad):
    """Doan ngon ngu tu chu (khong dung AI): km | vi | en | other (ky tu la, chu trong, hoac khong co chu)."""
    t = (ad.get("page_name", "") + " " + ad.get("body_text", "")).replace("N/A", " ")
    if re.search(r"[ក-៿]", t):
        return "km"
    if re.search(r"[ăâđêôơưàáạảãèéẹẻẽìíịỉĩòóọỏõùúụủũỳýỵỷỹ]", t, re.I):
        return "vi"
    alpha = [c for c in t if c.isalpha()]
    if len(alpha) < 5:
        return "other"
    return "en" if sum(1 for c in alpha if ord(c) < 128) / len(alpha) >= 0.8 else "other"


def norm(s):
    return re.sub(r"\s+", " ", (s or "")).strip()[:80]


def fetch(key, ad_id):
    req = urllib.request.Request(BASE + "?id=" + ad_id, headers={"x-api-key": key})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return r.status, json.loads(r.read().decode("utf-8")), int((time.time() - t0) * 1000)
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(txt), int((time.time() - t0) * 1000)
        except Exception:
            return e.code, {"_raw": txt[:300]}, int((time.time() - t0) * 1000)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--max", type=int, default=40)
    ap.add_argument("--neg", type=int, default=3)
    ap.add_argument("--all-ids", action="store_true")
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--new", type=int, default=0,
                    help="chon N ID MOI (khong thuoc 30 ad da ok), uu tien ngon ngu km va other; thay cho che do mac dinh")
    ap.add_argument("--other-quota", type=int, default=10, help="so ID 'other' toi da khi dung --new (con lai uu tien km)")
    ap.add_argument("--exclude-lang", default="", help="loai ngon ngu doan (vd vi hoac vi,en) khi dung --new")
    ap.add_argument("--no-kh-filter", action="store_true",
                    help="TAT bo loc ad tieng Khmer khi dung --new (mac dinh BAT, xem kh_filter.py)")
    a = ap.parse_args()

    ads = {r["ad_library_id"]: r for r in read_csv(ADS)}
    if a.new:
        reg0 = read_csv(REG) if os.path.exists(REG) else []
        done_ok = {r["ad_library_id"] for r in reg0 if (r.get("verify_status") or "").strip().lower() == "ok"}
        pending = {r["ad_library_id"] for r in reg0 if not (r.get("verify_status") or "").strip()}
        buckets = {"km": [], "other": [], "vi": [], "en": []}
        queried = set()  # ID da goi o cac lan truoc (ke ca ID gia khong co trong ads) -> khong goi lai, tiet kiem credit
        if os.path.isdir(OUT):
            for fn in os.listdir(OUT):
                if fn.startswith("compare_") and fn.endswith(".csv"):
                    queried |= {r["ad_library_id"] for r in read_csv(os.path.join(OUT, fn))}
        excl = {x.strip() for x in a.exclude_lang.split(",") if x.strip()}
        kh_ok = None  # bo loc quoc gia that: chi goi ad GIU (khong .vn, co dau hieu Khmer, khong chi tu tu khoa da bo)
        if not a.no_kh_filter:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            from kh_filter import kh_status, load_removed_keywords, KEEP
            rk = load_removed_keywords()
            kh_ok = {i for i, ad in ads.items() if kh_status(ad, rk)[0] == KEEP}
        for i, ad in ads.items():
            if i not in done_ok and i not in queried and lang_guess(ad) not in excl and (kh_ok is None or i in kh_ok):
                buckets[lang_guess(ad)].append(i)
        for k in excl:
            buckets[k] = []
        rr = random.Random(33)
        for b in buckets.values():
            rr.shuffle(b)
            b.sort(key=lambda x: x not in pending)  # uu tien ID dang cho verify de sau nay co doi chung web
        picked = buckets["other"][:a.other_quota]
        picked += buckets["km"][:a.new - len(picked)]
        for b in ("vi", "en"):
            if len(picked) < a.new:
                picked += buckets[b][:a.new - len(picked)]
        ids = picked[:a.new]
        web = {r["ad_library_id"]: (r.get("verify_status") or "").strip().lower() for r in reg0}
        print("Pool (khong tinh 30 ad da ok): " + ", ".join("%s=%d" % (k, len(v)) for k, v in buckets.items()))
        print("Chon %d ID MOI: " % len(ids) + ", ".join("%s=%d" % kv for kv in Counter(lang_guess(ads[i]) for i in ids).items()))
    elif a.all_ids:
        ids = sorted(ads)
        random.Random(5).shuffle(ids)
        ids = ids[:a.n]
        web = {}
    else:
        if not os.path.exists(REG):
            sys.exit("Chua co verify_registry.csv (chay verify_tool.py seed) hoac dung --all-ids")
        reg = read_csv(REG)
        ids = [r["ad_library_id"] for r in reg if (r.get("verify_status") or "").strip().lower() == "ok" and r["ad_library_id"] in ads]
        web = {r["ad_library_id"]: (r.get("verify_status") or "").strip().lower() for r in reg}
    rnd = random.Random(99)
    fake = []
    while len(fake) < a.neg:  # ID gia cung do dai 16 chu so, khong co trong du lieu
        x = str(rnd.randint(10**15, 10**16 - 1))
        if x not in ads:
            fake.append(x)
    todo = [(i, "real") for i in ids] + [(i, "fake") for i in fake]
    if len(todo) > a.max:
        sys.exit("Se goi %d request > --max %d. Tang --max hoac giam so ID." % (len(todo), a.max))
    print("Se goi %d request (%d ID that, %d ID gia). Moi request ~1 credit." % (len(todo), len(ids), len(fake)))
    if a.dry:
        for i, k in todo:
            print(" ", k, i)
        return

    key = getpass.getpass("Dan ScrapeCreators API key (chi nhap tai day, khong gui vao chat): ").strip()
    os.makedirs(RAW, exist_ok=True)
    rows = []
    for n, (i, kind) in enumerate(todo, 1):
        status, d, ms = fetch(key, i)
        with open(os.path.join(RAW, "%s_%s.json" % (i, kind)), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        a1 = ads.get(i, {})
        found = status == 200 and bool(d.get("adArchiveID") or d.get("pageID") or d.get("snapshot"))
        r = {"ad_library_id": i, "kind": kind, "http": status, "found_p2": "Y" if found else "N", "ms": ms,
             "credits_charged": d.get("credits_charged", ""), "credits_remaining": d.get("credits_remaining", ""),
             "page_match": "", "start_match": "", "active_p1": a1.get("is_active", ""), "active_p2": "",
             "caption_match": "", "web_status": web.get(i, ""), "lang_guess": lang_guess(a1) if a1 else "", "note": ""}
        if found:
            snap = d.get("snapshot") or {}
            r["page_match"] = "Y" if str(d.get("pageID") or snap.get("page_id")) == a1.get("page_id") else "N"
            dd = day_diff(day(d.get("startDate") or d.get("startDateString")), day(a1.get("start_date")))
            r["start_match"] = "" if dd is None else ("Y" if dd <= 1 else "N")  # cho lech 1 ngay vi mui gio
            r["active_p2"] = d.get("isActive", "")
            c1, c2 = norm(a1.get("body_text")), norm(body_of(snap))
            r["caption_match"] = "Y" if c1 == c2 else ("N" if c2 else "p2_trong")
            if d.get("targetedOrReachedCountries"):
                r["note"] = "countries=" + ",".join(map(str, d["targetedOrReachedCountries"]))
        else:
            r["note"] = (json.dumps(d, ensure_ascii=False)[:160])
        rows.append(r)
        print("[%02d/%d] %s %-4s http=%s found=%s page=%s start=%s cap=%s" % (n, len(todo), i, kind, status, r["found_p2"], r["page_match"], r["start_match"], r["caption_match"]))
        if status in (401, 402, 403):
            print("Dung som: HTTP %s (key sai / het credit / bi chan). Xem note." % status)
            break
        time.sleep(0.5)

    os.makedirs(OUT, exist_ok=True)
    tag = time.strftime("%m%d_%H%M")
    p = os.path.join(OUT, "compare_%s.csv" % tag)
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), quoting=csv.QUOTE_ALL)
        w.writeheader(); w.writerows(rows)

    real = [r for r in rows if r["kind"] == "real"]
    fk = [r for r in rows if r["kind"] == "fake"]
    L = ["=== TEST NHA CUNG CAP 2 (ScrapeCreators) - %s ===" % time.strftime("%Y-%m-%d %H:%M"),
         "Request: %d | credit con lai (cuoi): %s" % (len(rows), rows[-1]["credits_remaining"])]
    if real:
        fnd = [r for r in real if r["found_p2"] == "Y"]
        L.append("ID that: %d | P2 tim thay: %d (%.1f%%)  [%s]" % (len(real), len(fnd), 100 * len(fnd) / len(real),
                 "ID moi, CHUA doi chieu web" if a.new else "tat ca da ok tren web neu dung registry"))
        for k, lab in (("page_match", "page_id khop"), ("start_match", "ngay bat dau khop (+-1 ngay)"), ("caption_match", "caption 80 ky tu khop")):
            c = Counter(r[k] for r in fnd)
            L.append("  %-30s Y=%d N=%d khac=%d" % (lab, c.get("Y", 0), c.get("N", 0), len(fnd) - c.get("Y", 0) - c.get("N", 0)))
        same = sum(1 for r in fnd if str(r["active_p1"]).lower() == str(r["active_p2"]).lower())
        L.append("  is_active giong P1: %d/%d" % (same, len(fnd)))
    if fk:
        L.append("ID gia (doi chung am): %d | P2 tra 'tim thay': %d  -> neu >0 thi 'found' cua P2 KHONG dang tin" % (len(fk), sum(1 for r in fk if r["found_p2"] == "Y")))
        L.append("  HTTP tra ve: " + ", ".join("%s=%d" % kv for kv in Counter(r["http"] for r in fk).items()))
    L.append("File chi tiet: " + p)
    open(os.path.join(OUT, "summary_%s.txt" % tag), "w", encoding="utf-8").write("\n".join(L))
    print("\n" + "\n".join(L))


if __name__ == "__main__":
    main()
