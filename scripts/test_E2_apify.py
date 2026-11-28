# Test E2: lay bai viet tren Page qua Apify (apify/facebook-posts-scraper) de khop ad -> bai goc.
#
# Vi sao dung Apify thay ScrapeCreators cho buoc nay:
#   ScrapeCreators KHONG co bo loc ngay -> phai cuon nguoc 45-132 bai/Page moi cham toi
#   ngay ad bat dau. Apify co onlyPostsNewerThan / onlyPostsOlderThan -> chi lay dung cua so quanh ngay ad chay.
#
# Gia (plan FREE, actor apify/facebook-posts-scraper):
#   actor-start $0.006 + moi bai $0.005 + phu phi loc ngay $0.002   (Apify tinh theo bai THUC TRA VE, khong theo limit)
#   Han muc FREE $5/chu ky (chu ky bat dau 19/11).
#
# Chay:  python -X utf8 scripts/test_E2_apify.py --page-ids 227193630486710 --max 40 --dry
#        python -X utf8 scripts/test_E2_apify.py --ad-ids-file evidence\E_engagement\ids_to_check.csv --budget-usd 3 --workers 3
#   --page-ids     danh sach page_id (phay). Mac dinh: 1 Page re nhat de thu.
#   --ad-ids-file  CSV co cot ad_library_id: chi kiem cac ad nay (thay cho --page-ids)
#   --budget-usd   TRAN chi phi cho lan chay: ngung nhan job moi khi (da chi + du phong cac job dang chay) cham tran
#   --workers      so job chay song song (plan FREE toi da 5 job dong thoi)
#   --days-before / --days-after  cua so quanh ad_start, mac dinh 2 / 7
#   --dry          chi in job + uoc tinh chi phi + muc dung thang nay, khong goi actor
# Token doc tu ~/.apify_token (hoac --token-file), KHONG luu vao file/log.
#
# KET LUAN tung ad (de khong lap lai loi 'khong thay bai = dark post'):
#   KHOP                                  : ad nam trong 1 bai -> doc like/comment/share/view cua BAI
#   KHONG KHOP (co bai trong cua so)      : co bai trong cua so ngay nhung khong bai nao khop -> nghi dark post (chua chac chan)
#   KHONG CO BAI TRONG CUA SO             : 0 bai tra ve (Page rieng tu / khong dang / bai da xoa) -> CHUA ket luan
#   LOI CHAY ACTOR                        : run that bai -> CHUA ket luan
import argparse, csv, json, os, sys, threading, time, urllib.request, urllib.error, urllib.parse
import datetime as dt
import importlib.util
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, "evidence")
ADS = os.path.join(EV, "B_searchapi", "ads_B_searchapi.csv")
OUT = os.path.join(EV, "E2_apify")
RAW = os.path.join(OUT, "raw")
ACTOR = "apify~facebook-posts-scraper"
API = "https://api.apify.com/v2"

# dung lai thuat toan khop da kiem chung o test_E_engagement.py
_spec = importlib.util.spec_from_file_location("engE", os.path.join(ROOT, "scripts", "test_E_engagement.py"))
eng = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eng)

PRICE_START, PRICE_POST, PRICE_FILTER = 0.006, 0.005, 0.002
RESERVE_PER_JOB = 0.12  # du phong cho 1 job dang chay (job do ~ $0.04-0.16 da do duoc)


def read_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def api(path, key, method="GET", body=None):
    url = "%s%s%s" % (API, path, "&" if "?" in path else "?")
    url += urllib.parse.urlencode({"token": key})
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(txt)
        except Exception:
            return e.code, {"_raw": txt[:400]}
    except Exception as e:
        return 0, {"_error": str(e)[:200]}


def month_usage(key):
    st, d = api("/users/me/limits", key)
    data = (d or {}).get("data") or {}
    return (data.get("current") or {}).get("monthlyUsageUsd"), (data.get("limits") or {}).get("maxMonthlyUsageUsd")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--page-ids", default="")
    ap.add_argument("--ad-ids-file", default="")
    ap.add_argument("--max", type=int, default=200,
                    help="resultsLimit. LUU Y: Apify tinh tien theo so bai TRA VE, khong theo limit -> dat cao de khong bi cat ngang")
    ap.add_argument("--days-before", type=int, default=2)
    ap.add_argument("--days-after", type=int, default=7)
    ap.add_argument("--min-cov", type=float, default=0.5)
    ap.add_argument("--include-private", action="store_true",
                    help="van chay Page da biet la RIENG TU (mac dinh bo qua, xem probe_private_pages.py)")
    ap.add_argument("--budget-usd", type=float, default=0.0)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--token-file", default="~/.apify_token")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    ads = read_csv(ADS)
    if a.ad_ids_file:
        want_ids = {r["ad_library_id"] for r in read_csv(a.ad_ids_file)}
        targets = {}
        for r in ads:
            if r["ad_library_id"] in want_ids and r["start_date"] != "N/A" and r["body_text"] != "N/A":
                targets.setdefault(r["page_id"], []).append(r)
    else:
        want = [x.strip() for x in a.page_ids.split(",") if x.strip()] or ["227193630486710"]  # Kohnan: re nhat de thu
        targets = {}
        for pid in want:
            rs = [r for r in ads if r["page_id"] == pid and r["start_date"] != "N/A"]
            if rs:
                targets[pid] = rs
    if not targets:
        sys.exit("Khong tim thay ad nao de kiem.")

    # Loc tu dau Page RIENG TU (page_status.csv, tao boi probe_private_pages.py): khong chay actor, ghi ro 'khong doc duoc'
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    from page_status import private_pages
    priv = set() if a.include_private else private_pages()
    priv_targets = {pid: rs for pid, rs in targets.items() if pid in priv}
    for pid in priv_targets:
        del targets[pid]
    if priv_targets:
        print("Bo qua %d Page RIENG TU (%d ad) theo page_status.csv; dung --include-private de chay lai."
              % (len(priv_targets), sum(len(v) for v in priv_targets.values())))
    if not targets:
        sys.exit("Tat ca Page deu rieng tu - khong co gi de chay.")

    jobs = []
    for pid, rs in targets.items():
        # MOT JOB CHO MOI ngay ad_start KHAC NHAU (1 Page co the co ad bat dau o cac thang khac nhau;
        # dung chung cua so cua ngay som nhat se tim sai khoang -> luon 'khong khop'. Da bi loi nay.)
        by_start = {}
        for r in rs:
            by_start.setdefault(r["start_date"][:10], []).append(r)
        for s0, group in sorted(by_start.items()):
            d0 = dt.date.fromisoformat(s0)
            jobs.append({"pid": pid, "ads": group, "ad_start": s0,
                         "newer": (d0 - dt.timedelta(days=a.days_before)).isoformat(),
                         "older": (d0 + dt.timedelta(days=a.days_after)).isoformat(),
                         "url": "https://www.facebook.com/profile.php?id=%s" % pid})

    n_ads = sum(len(j["ads"]) for j in jobs)
    fixed = len(jobs) * (PRICE_START + PRICE_FILTER)
    print("Job: %d (moi job = 1 Page x 1 ngay ad_start) | %d ad | resultsLimit %d" % (len(jobs), n_ads, a.max))
    print("Chi phi co dinh: $%.2f + $0.005/bai tra ve. Uoc tinh thuc te $%.2f - $%.2f (3 - 10 bai/cua so, da do $0.02-$0.16/job)"
          % (fixed, fixed + 3 * PRICE_POST * len(jobs), fixed + 10 * PRICE_POST * len(jobs)))
    for j in jobs[:60]:
        print("  %s | %-20s | ad_start %s | %d ad | cua so %s .. %s" % (
            j["pid"], j["ads"][0]["page_name"][:18], j["ad_start"], len(j["ads"]), j["newer"], j["older"]))
    key = None
    tp = os.path.expandvars(os.path.expanduser(a.token_file))
    if os.path.exists(tp):
        key = open(tp, encoding="utf-8").read().strip()
        used, lim = month_usage(key)
        if used is not None:
            print("Muc dung Apify chu ky nay: $%.2f / $%.2f (con $%.2f)" % (used, lim or 0, (lim or 0) - used))
    if a.dry:
        return
    if not key:
        sys.exit("Khong doc duoc token: %s" % tp)

    os.makedirs(RAW, exist_ok=True)
    lock = threading.Lock()
    state = {"spent": 0.0, "inflight": 0, "skipped": 0}

    used0, lim0 = month_usage(key)  # muc dung THAT cua tai khoan truoc khi chay

    def run_job(j):
        with lock:
            over = a.budget_usd and state["spent"] + (state["inflight"] + 1) * RESERVE_PER_JOB > a.budget_usd
            if not over and a.budget_usd and used0 is not None:
                # usageTotalUsd cua tung run CHI TINH PHAN RUN, bo sot phi doc dataset/API -> lan 20/11 tong thuc cua
                # tai khoan cao hon tong cac run ~25% ($3,40 so voi $2,73). Doi chieu voi muc dung that cua tai khoan.
                now, _l = month_usage(key)
                if now is not None and (now - used0) + (state["inflight"] + 1) * RESERVE_PER_JOB > a.budget_usd:
                    over = True
                if now is not None and lim0 and now >= lim0 - 0.15:
                    over = True
            if over:
                state["skipped"] += 1
                return j, None, 0.0, "BO_QUA_HET_NGAN_SACH"
            state["inflight"] += 1
        status, cost, posts, err = "", 0.0, [], ""
        try:
            payload = {"startUrls": [{"url": j["url"]}], "resultsLimit": a.max,
                       "onlyPostsNewerThan": j["newer"], "onlyPostsOlderThan": j["older"]}
            st, d = api("/acts/%s/runs" % ACTOR, key, "POST", payload)
            if st not in (200, 201):
                return j, None, 0.0, "HTTP %s %s" % (st, json.dumps(d, ensure_ascii=False)[:150])
            run = d.get("data", {})
            run_id, ds_id = run.get("id"), run.get("defaultDatasetId")
            d2 = {}
            for _ in range(120):
                st2, d2 = api("/actor-runs/%s" % run_id, key)
                status = (d2.get("data") or {}).get("status")
                if status in ("SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"):
                    break
                time.sleep(5)
            cost = float((d2.get("data") or {}).get("usageTotalUsd") or 0)
            st3, d3 = api("/datasets/%s/items" % ds_id, key)
            posts = d3 if isinstance(d3, list) else (d3.get("items") or [])
            with open(os.path.join(RAW, "%s_page_%s.json" % (run_id, j["pid"])), "w", encoding="utf-8") as f:
                json.dump(posts, f, ensure_ascii=False, indent=1)
            print("  %s | %-18s | run %s %s | $%.4f | %d bai" % (j["pid"], j["ads"][0]["page_name"][:18], run_id, status, cost, len(posts)), flush=True)
            if status != "SUCCEEDED":
                err = "run status=" + str(status)
            return j, posts, cost, err
        finally:
            with lock:
                state["inflight"] -= 1
                state["spent"] += cost

    rows, results = [], []
    with ThreadPoolExecutor(max_workers=max(1, a.workers)) as ex:
        results = list(ex.map(run_job, jobs))

    total_cost = 0.0
    for pid, rs in priv_targets.items():
        for r in rs:
            rows.append({"ad_library_id": r["ad_library_id"], "page_id": pid, "page_name": r["page_name"],
                         "ad_start_date": r["start_date"][:10], "ad_caption_70": eng.norm(r["body_text"], 70), "job_cost_usd": 0,
                         "match": "khong_chay", "score": 0, "posts_loaded": 0,
                         "ket_luan": "KHONG DOC DUOC (Page rieng tu) - bo qua"})
    for j, posts, cost, err in results:
        total_cost += cost
        for r in j["ads"]:
            base = {"ad_library_id": r["ad_library_id"], "page_id": j["pid"], "page_name": r["page_name"],
                    "ad_start_date": r["start_date"][:10], "ad_caption_70": eng.norm(r["body_text"], 70), "job_cost_usd": round(cost, 4)}
            if posts is None:
                rows.append(dict(base, match="khong_chay", score=0, posts_loaded=0,
                                 ket_luan="BO QUA (het ngan sach)" if err == "BO_QUA_HET_NGAN_SACH" else "LOI CHAY ACTOR - chua ket luan", note=err))
                continue
            p, score, kind = eng.best_match(r["body_text"], posts, a.min_cov)
            if kind in ("contained", "lcs"):
                kl = "KHOP"
            elif err:
                kl = "LOI CHAY ACTOR - chua ket luan"
            elif not posts:
                kl = "KHONG CO BAI TRONG CUA SO - chua ket luan"
            elif kind == "ad_text_qua_ngan":
                kl = "CHUA KET LUAN (caption qua ngan)"
            else:
                kl = "KHONG KHOP (co bai trong cua so) - nghi dark post"
            rows.append(dict(base, match=kind, score=round(score, 3), posts_loaded=len(posts), ket_luan=kl, note=err,
                             post_id=(p or {}).get("postId", ""), post_url=(p or {}).get("url", "") or (p or {}).get("permalink", ""),
                             # Apify dung ten field KHAC tai lieu: likes / shares / comments (int, KHONG phai *Count).
                             # Chi giu like / share / view (bo comment theo yeu cau 20/11).
                             like_count=(p or {}).get("likes", ""),
                             share_count=(p or {}).get("shares", ""),
                             view_count=(p or {}).get("viewsCount", (p or {}).get("videoPostViewCount", "")),
                             post_text_70=eng.norm((p or {}).get("text") or (p or {}).get("caption"), 70)))

    tag = time.strftime("%m%d_%H%M")
    p_csv = os.path.join(OUT, "matches_%s.csv" % tag)
    names = []
    for r in rows:
        for k in r:
            if k not in names:
                names.append(k)
    with open(p_csv, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=names, quoting=csv.QUOTE_ALL, restval="")
        w.writeheader(); w.writerows(rows)

    kh = [r for r in rows if r["ket_luan"] == "KHOP"]
    used2, lim2 = month_usage(key)
    L = ["=== TEST E2 (Apify posts) - %s ===" % time.strftime("%Y-%m-%d %H:%M"),
         "Job: %d | ad: %d | chi phi thuc (tong usageTotalUsd cac run): $%.4f | trung binh $%.4f/ad" % (len(jobs), len(rows), total_cost, total_cost / max(1, len(rows))),
         "Muc dung Apify sau khi chay: %s / %s" % ("$%.2f" % used2 if used2 is not None else "?", "$%.2f" % lim2 if lim2 else "?"), ""]
    for k, v in Counter(r["ket_luan"].split(" - ")[0] for r in rows).most_common():
        L.append("  %-48s %d" % (k, v))
    checkable = len(kh) + sum(1 for r in rows if r["ket_luan"].startswith("KHONG KHOP"))
    L.append("")
    L.append("KHOP: %d/%d ad = %.0f%% | tren ad kiem duoc (khop + khong khop co bai): %d/%d = %.0f%%"
             % (len(kh), len(rows), 100.0 * len(kh) / max(1, len(rows)), len(kh), checkable, 100.0 * len(kh) / max(1, checkable)))
    for r in kh:
        L.append("  KHOP %-22s like=%s share=%s view=%s" % (r["page_name"][:20], r.get("like_count"), r.get("share_count"), r.get("view_count")))
    L += ["", "LUU Y: so lieu la cua BAI VIET (organic + moi ad dung chung bai), KHONG phai rieng tung ad; 'view' chi co o bai video; khong lay comment.", "File: " + p_csv]
    txt = "\n".join(L)
    open(os.path.join(OUT, "summary_%s.txt" % tag), "w", encoding="utf-8").write(txt)
    print("\n" + txt)


if __name__ == "__main__":
    main()
