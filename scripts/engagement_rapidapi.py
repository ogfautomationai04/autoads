# -*- coding: utf-8 -*-
"""Lay tuong tac (reaction/like/share/comment/view) cua ad qua RapidAPI facebook-scraper3 - ban TOI UU request.

Toi uu (so voi test_G_rapidapi.py, ~4-5 request/ad):
  1. Chi chay ad da qua AI loc (mac dinh: file *_filtered.csv moi nhat, ai_relevance=relevant).
  2. Gom theo Page: moi Page doi ID ho so 1 lan, tai bai 1 lan cho cac khoang ngay cua MOI ad tren Page do.
  3. Hai luot: luot 1 chi +-3 ngay quanh ngay ad chay (8/9 bai khop nam trong +-1 ngay);
     luot 2 (--deep) moi tai sau them cho ad chua khop.
  4. Cache vinh vien: ID ho so, bai da tai va KHOANG NGAY DA PHU -> lan sau chi tai phan con thieu.
  5. Bo qua Page rieng tu (page_status.csv) va Page da thu >= 2 lan ma 0 khop (--no-skip de tat).
  6. Doc header X-RateLimit-Requests-Remaining, dung truoc khi het goi (--reserve).

Chay:
  python scripts/engagement_rapidapi.py --dry-run                 # chi uoc tinh so request, KHONG goi API
  python scripts/engagement_rapidapi.py --max-requests 200        # chay that
  python scripts/engagement_rapidapi.py --deep --deep-days 200    # them luot 2 cho ad chua khop
  python scripts/engagement_rapidapi.py --ad-ids-file ids.csv     # chi chay danh sach ad (cot ad_library_id)
  python scripts/engagement_rapidapi.py --seed-from-raw           # nap cache tu evidence/G_rapidapi/raw (0 request)

Ket qua: evidence/G_rapidapi/engagement_<tag>.csv ; cache: evidence/G_rapidapi/cache/
Key: ~/.rapidapi_key (khong in, khong ghi file).
"""
import argparse, csv, datetime, glob, json, os, sys, time, urllib.parse, urllib.request, urllib.error
from collections import defaultdict, Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_E_engagement import best_match, read_csv
from page_status import private_pages

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, "evidence")
ADS = os.path.join(EV, "B_searchapi", "ads_B_searchapi.csv")
GDIR = os.path.join(EV, "G_rapidapi")
CACHE = os.path.join(GDIR, "cache")
RAW = os.path.join(GDIR, "raw")
HOST = "facebook-scraper3.p.rapidapi.com"
D = datetime.date


# ---------------- cache ----------------
def jload(name, default):
    p = os.path.join(CACHE, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


def jsave(name, obj):
    os.makedirs(CACHE, exist_ok=True)
    with open(os.path.join(CACHE, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def merge_iv(ivs):
    """Gop cac khoang [a,b] (chuoi ISO) chong/ke nhau."""
    out = []
    for a, b in sorted(ivs):
        if out and D.fromisoformat(a) <= D.fromisoformat(out[-1][1]) + datetime.timedelta(days=1):
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def gaps(a, b, covered):
    """Phan cua [a,b] CHUA nam trong covered."""
    res, cur = [], D.fromisoformat(a)
    end = D.fromisoformat(b)
    for ca, cb in merge_iv(covered):
        ca, cb = D.fromisoformat(ca), D.fromisoformat(cb)
        if cb < cur:
            continue
        if ca > end:
            break
        if ca > cur:
            res.append([str(cur), str(min(end, ca - datetime.timedelta(days=1)))])
        cur = max(cur, cb + datetime.timedelta(days=1))
        if cur > end:
            break
    if cur <= end:
        res.append([str(cur), str(end)])
    return res


def pdate(p):
    ts = str(p.get("timestamp", ""))
    return str(D.fromtimestamp(int(ts))) if ts.isdigit() else ""


# ---------------- API ----------------
class Api:
    def __init__(self, key, max_req, reserve, dry):
        self.key, self.max_req, self.reserve, self.dry = key, max_req, reserve, dry
        self.n, self.remaining, self.stopped = 0, None, ""

    def can(self):
        if self.n >= self.max_req:
            self.stopped = f"cham --max-requests {self.max_req}"
        elif self.remaining is not None and self.remaining <= self.reserve:
            self.stopped = f"goi con {self.remaining} request (<= --reserve {self.reserve})"
        return not self.stopped

    def get(self, path, params, tag):
        if self.dry:
            self.n += 1
            return 0, {}
        if not self.can():
            return None, None
        self.n += 1
        url = f"https://{HOST}{path}?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"x-rapidapi-key": self.key, "x-rapidapi-host": HOST})
        http, body = 0, None
        for _ in range(2):
            try:
                with urllib.request.urlopen(req, timeout=90) as r:
                    http, body, h = r.status, json.loads(r.read().decode("utf-8")), r.headers
            except urllib.error.HTTPError as e:
                http, h = e.code, e.headers
                try: body = json.loads(e.read().decode("utf-8"))
                except Exception: body = {"_error": f"HTTP {e.code}"}
            except Exception as e:
                http, body, h = 0, {"_error": str(e)[:200]}, {}
            rem = h.get("X-RateLimit-Requests-Remaining") if h else None
            if rem is not None and str(rem).isdigit():
                self.remaining = int(rem)
            if http != 0:
                break
            time.sleep(5)
        os.makedirs(RAW, exist_ok=True)
        with open(os.path.join(RAW, f"{tag}.json"), "w", encoding="utf-8") as f:
            json.dump({"http": http, "path": path, "params": params, "body": body}, f, ensure_ascii=False, indent=1)
        time.sleep(1.2)
        return http, body


def results_of(body):
    if isinstance(body, dict) and isinstance(body.get("results"), list):
        return [dict(p, text=p.get("message") or p.get("text") or "") for p in body["results"] if isinstance(p, dict)]
    return []


# ---------------- seed cache from earlier raw ----------------
def seed_from_raw():
    pids, posts, cov = jload("profile_ids.json", {}), jload("posts.json", {}), jload("covered.json", {})
    n_p = n_post = 0
    for f in glob.glob(os.path.join(RAW, "*.json")):
        d = json.load(open(f, encoding="utf-8"))
        prm, body = d.get("params") or {}, d.get("body")
        if d.get("path") == "/page/page_id" and isinstance(body, dict) and body.get("page_id"):
            u = prm.get("url", "")
            pid = u.rstrip("/").split("/")[-1].split("id=")[-1]
            if pid.isdigit() and pid not in pids:
                pids[pid] = body["page_id"]; n_p += 1
        if d.get("path") == "/page/posts" and isinstance(body, dict):
            prof = prm.get("page_id")
            got = results_of(body)
            bucket = posts.setdefault(prof, {})
            for p in got:
                if p.get("post_id") and p["post_id"] not in bucket:
                    bucket[p["post_id"]] = p; n_post += 1
            # khoang da phu: tu bai cu nhat trang nay toi end_date (trang 1) / bai moi nhat (trang sau)
            ds = sorted(x for x in (pdate(p) for p in got) if x)
            end = prm.get("end_date") if not prm.get("cursor") else (ds[-1] if ds else None)
            if prm.get("start_date") and end:
                start = prm["start_date"] if (not body.get("cursor")) else (ds[0] if ds else None)
                if start:
                    cov.setdefault(prof, []).append([start, end])
    # profile H&S doi duoc o lan tham do (raw bi ghi de)
    pids.setdefault("100273638727825", "100063679554712")
    for k in cov:
        cov[k] = merge_iv(cov[k])
    jsave("profile_ids.json", pids); jsave("posts.json", posts); jsave("covered.json", cov)
    print(f"Seed: +{n_p} profile_id, +{n_post} bai, {len(cov)} Page co khoang da phu (0 request).")


# ---------------- main ----------------
def eng(p):
    re_ = p.get("reactions") or {}
    return {"tong_reaction": p.get("reactions_count", ""), "like": re_.get("like", ""), "love": re_.get("love", ""),
            "care": re_.get("care", ""), "haha": re_.get("haha", ""), "wow": re_.get("wow", ""), "sad": re_.get("sad", ""),
            "angry": re_.get("angry", ""), "share": p.get("reshare_count", ""), "comment": p.get("comments_count", ""),
            "view": p.get("video_view_count") or "", "ngay_dang_bai": pdate(p), "link_bai_viet": p.get("url", "")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key-file", default="~/.rapidapi_key")
    ap.add_argument("--ai-file", default="", help="file AI da loc (mac dinh: *_filtered.csv moi nhat)")
    ap.add_argument("--include-borderline", action="store_true")
    ap.add_argument("--ad-ids-file", default="", help="CSV co cot ad_library_id -> chi chay cac ad nay (bo qua AI loc)")
    ap.add_argument("--days", type=int, default=3, help="luot 1: +- so ngay quanh ngay ad chay")
    ap.add_argument("--max-pages", type=int, default=3, help="so trang toi da cho moi khoang ngay (3 bai/trang)")
    ap.add_argument("--deep", action="store_true", help="luot 2 cho ad chua khop")
    ap.add_argument("--deep-days", type=int, default=200)
    ap.add_argument("--deep-max-pages", type=int, default=6)
    ap.add_argument("--max-requests", type=int, default=100)
    ap.add_argument("--reserve", type=int, default=3, help="giu lai N request cua goi")
    ap.add_argument("--no-skip", action="store_true", help="khong bo qua Page da thu >=2 lan 0 khop")
    ap.add_argument("--min-cov", type=float, default=0.5)
    ap.add_argument("--dry-run", action="store_true", help="chi uoc tinh, khong goi API")
    ap.add_argument("--seed-from-raw", action="store_true")
    a = ap.parse_args()

    if a.seed_from_raw:
        seed_from_raw()
        return

    ads = {r["ad_library_id"]: r for r in read_csv(ADS)}
    if a.ad_ids_file:
        ids = [r["ad_library_id"] for r in read_csv(a.ad_ids_file)]
        meta = {i: {} for i in ids}
    else:
        f = a.ai_file or sorted(glob.glob(os.path.join(EV, "C_ai_filter", "results_*_filtered.csv")))[-1]
        ok = {"relevant", "borderline"} if a.include_borderline else {"relevant"}
        meta = {r["ad_library_id"]: r for r in read_csv(f) if r.get("ai_relevance") in ok}
        ids = list(meta)
        print(f"Dau vao: {os.path.basename(f)} -> {len(ids)} ad ({'/'.join(sorted(ok))})")

    priv = private_pages()
    pids, posts, cov, tries = jload("profile_ids.json", {}), jload("posts.json", {}), jload("covered.json", {}), jload("page_tries.json", {})
    key = "" if a.dry_run else open(os.path.expanduser(a.key_file), encoding="utf-8").read().strip()
    api = Api(key, a.max_requests, a.reserve, a.dry_run)
    tag = datetime.datetime.now().strftime("%m%d_%H%M")

    by_page, rows = defaultdict(list), {}
    for i in ids:
        ad = ads.get(i)
        if not ad:
            continue
        rows[i] = {"ad_library_id": i, "page_name": ad["page_name"], "page_id": ad["page_id"], "ad_bat_dau": ad["start_date"][:10],
                   "category": meta.get(i, {}).get("category", ""), "caption": ad.get("body_text", "")}
        by_page[ad["page_id"]].append(i)
    print(f"{len(rows)} ad tren {len(by_page)} Page")

    def match_page(pid, prof, aids):
        pool = list((posts.get(prof) or {}).values())
        for i in aids:
            if rows[i].get("trang_thai") == "Tìm được bài":
                continue
            p, sc, kieu = best_match(rows[i]["caption"], pool, a.min_cov) if pool else (None, 0, "khong_co_bai")
            rows[i]["kieu_khop"] = kieu
            if p:
                rows[i].update(eng(p)); rows[i]["trang_thai"] = "Tìm được bài"

    def fetch(prof, lo, hi, max_pages, tagp):
        """Tai bai cho cac khoang chua phu trong [lo,hi]. -> True neu phu du."""
        full = True
        for g0, g1 in gaps(lo, hi, cov.get(prof, [])):
            cursor, pages, oldest = None, 0, None
            while pages < max_pages:
                params = {"page_id": prof, "start_date": g0, "end_date": g1}
                if cursor: params["cursor"] = cursor
                if not a.dry_run and not api.can():
                    return False
                http, b = api.get("/page/posts", params, f"{prof}_{g0}_{g1}_p{pages+1}_{tagp}")
                pages += 1
                if a.dry_run:
                    break  # uoc tinh: 1 request / khoang
                got = results_of(b)
                for p in got:
                    if p.get("post_id"): posts.setdefault(prof, {})[p["post_id"]] = p
                ds = [x for x in (pdate(p) for p in got) if x]
                if ds: oldest = min(ds + ([oldest] if oldest else []))
                cursor = (b or {}).get("cursor") if isinstance(b, dict) else None
                if not got or not cursor:
                    cov.setdefault(prof, []).append([g0, g1]); oldest = None; break
            else:
                full = False
            if oldest:  # dung vi het trang: chi phu tu bai cu nhat da thay
                cov.setdefault(prof, []).append([oldest, g1]); full = False
            cov[prof] = merge_iv(cov.get(prof, []))
        return full

    def run_pass(days_before, days_after, max_pages, only_unmatched, label):
        for pid, aids in by_page.items():
            todo = [i for i in aids if not (only_unmatched and rows[i].get("trang_thai") == "Tìm được bài")]
            if not todo:
                continue
            if pid in priv:
                for i in todo: rows[i]["trang_thai"] = "Page riêng tư (bỏ qua)"
                continue
            t = tries.get(pid, {})
            if not a.no_skip and t.get("tries", 0) >= 2 and t.get("matched", 0) == 0 and label == "luot1":
                for i in todo: rows[i]["trang_thai"] = "Bỏ qua (Page đã thử >=2 lần, 0 khớp)"
                continue
            if pid not in pids:
                if a.dry_run:
                    api.n += 1; prof = f"?{pid}"
                else:
                    if not api.can():
                        for i in todo: rows[i]["trang_thai"] = "Chưa chạy (hết ngân sách)"
                        continue
                    prof = ""
                    for u in (f"https://www.facebook.com/{pid}", f"https://www.facebook.com/profile.php?id={pid}"):
                        http, b = api.get("/page/page_id", {"url": u}, f"{pid}_pageid_{tag}")
                        prof = (b or {}).get("page_id") or "" if isinstance(b, dict) else ""
                        if prof or not api.can(): break
                    if prof: pids[pid] = prof
            prof = pids.get(pid) or (f"?{pid}" if a.dry_run else "")
            if not prof:
                for i in todo: rows[i]["trang_thai"] = "Không đổi được ID Page"
                continue
            ivs = merge_iv([[str(D.fromisoformat(rows[i]["ad_bat_dau"]) - datetime.timedelta(days=days_before)),
                             str(D.fromisoformat(rows[i]["ad_bat_dau"]) + datetime.timedelta(days=days_after))] for i in todo])
            full = True
            for lo, hi in ivs:
                full &= fetch(prof, lo, hi, max_pages, f"{label}_{tag}")
            if not a.dry_run:
                match_page(pid, prof, todo)
                for i in todo:
                    if rows[i].get("trang_thai") != "Tìm được bài":
                        rows[i]["trang_thai"] = ("Không khớp (đã phủ " + label + ")") if full else ("Chưa đủ sâu (" + label + ")")
                if label == "luot1":
                    t = tries.setdefault(pid, {"tries": 0, "matched": 0})
                    t["tries"] += 1; t["matched"] += sum(1 for i in todo if rows[i].get("trang_thai") == "Tìm được bài")

    run_pass(a.days, a.days, a.max_pages, False, "luot1")
    if api.stopped:
        print("Het ngan sach o luot 1:", api.stopped, "-> phan con lai chi khop voi bai da co trong cache")
    if a.deep and not api.stopped:
        run_pass(a.deep_days, a.days, a.deep_max_pages, True, "luot2")

    if a.dry_run:
        n_pid = sum(1 for p in by_page if p not in pids and p not in priv)
        print(f"\nDRY-RUN: uoc tinh toi thieu {api.n} request (doi ID: {n_pid}, tai bai: {api.n - n_pid}); "
              "Page dang day can them trang -> thuc te co the cao hon ~30-50%.")
        return

    jsave("profile_ids.json", pids); jsave("posts.json", posts); jsave("covered.json", cov); jsave("page_tries.json", tries)
    cols = ["ad_library_id", "page_name", "page_id", "ad_bat_dau", "category", "caption", "trang_thai", "tong_reaction", "like", "love",
            "care", "haha", "wow", "sad", "angry", "share", "comment", "view", "ngay_dang_bai", "link_bai_viet", "kieu_khop"]
    for r in rows.values():
        r.setdefault("trang_thai", "Chưa chạy (hết ngân sách)")
    p = os.path.join(GDIR, f"engagement_{tag}.csv")
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows.values())
    print(f"\nRequest da dung: {api.n} | goi con: {api.remaining}")
    print(dict(Counter(r["trang_thai"] for r in rows.values())))
    print("Da ghi:", p)


if __name__ == "__main__":
    main()
