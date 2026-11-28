# -*- coding: utf-8 -*-
"""Thu RapidAPI 'facebook-scraper3' (krasnoludkolo) de lay bai goc + like/share/view cua ad.

Cau hoi can tra loi: API nay co lay duoc bai cua cac ad ma ScrapeCreators/Apify KHONG khop
(nghi dark post) hay khong?

Moi ad (tuan tu, dem request, dung khi cham --max-requests):
  1. GET /ads/details?ad_archive_id&country=KH&page_id  -> co post_id / link bai goc khong?
  2. Neu co post_id -> GET /post?post_id               -> like/share/view
  3. Neu khong       -> GET /search/posts?query=<dau caption>&start_date&end_date -> so khop caption

Key: ~/.rapidapi_key (khong in ra, khong ghi file).
Chay:
  python scripts/test_G_rapidapi.py --probe 1      # 1 ad, chi luu raw de xem cau truc
  python scripts/test_G_rapidapi.py --n-match 10 --n-nomatch 10 --max-requests 80
"""
import argparse, csv, datetime, json, os, re, sys, time, urllib.parse, urllib.request, urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_E_engagement import best_match, norm, read_csv  # dung lai bo so khop da kiem chung

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, "evidence")
ADS = os.path.join(EV, "B_searchapi", "ads_B_searchapi.csv")
FINAL = os.path.join(EV, "C_ai_filter", "results_deepseek_deepseek-v4.1-flash_1120_0910_filtered_engagement_final.csv")
OUT = os.path.join(EV, "G_rapidapi")
RAW = os.path.join(OUT, "raw")
HOST = "facebook-scraper3.p.rapidapi.com"

N_REQ = 0


def get(key, path, params, tag, max_req):
    global N_REQ
    if N_REQ >= max_req:
        return None, {"_skip": "het ngan sach request"}
    N_REQ += 1
    url = f"https://{HOST}{path}?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"x-rapidapi-key": key, "x-rapidapi-host": HOST})
    http, body = 0, None
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                http, body = r.status, json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            http = e.code
            try: body = json.loads(e.read().decode("utf-8"))
            except Exception: body = {"_error": f"HTTP {e.code}"}
        except Exception as e:
            http, body = 0, {"_error": str(e)[:200]}
        if http != 0:
            break
        time.sleep(5)
    os.makedirs(RAW, exist_ok=True)
    with open(os.path.join(RAW, f"{tag}.json"), "w", encoding="utf-8") as f:
        json.dump({"http": http, "path": path, "params": params, "body": body}, f, ensure_ascii=False, indent=1)
    time.sleep(1.2)  # goi Basic: 1000 req/gio, de du
    return http, body


def walk(o, pre=""):
    """Duyet JSON -> (duong_dan, gia_tri) cho moi la."""
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, f"{pre}.{k}" if pre else k)
    elif isinstance(o, list):
        for i, v in enumerate(o[:50]):
            yield from walk(v, f"{pre}[{i}]")
    else:
        yield pre, o


POST_KEY = re.compile(r"(post_id|story_fbid|top_level_post_id|effective_object_story|object_story|permalink|post_url|fbid)$", re.I)


def find_post_refs(body):
    """Tim moi truong co the la ID/link bai goc trong ket qua ad details."""
    refs = []
    for path, v in walk(body):
        leaf = path.split(".")[-1].split("[")[0]
        if v in (None, "", 0):
            continue
        if POST_KEY.search(leaf) or (isinstance(v, str) and re.search(r"facebook\.com/.+/(posts|videos|photos)/|story_fbid=|/permalink", v)):
            refs.append((path, str(v)[:200]))
    return refs


def posts_from_search(body):
    """Chuan hoa ket qua /search/posts -> list dict co 'text'."""
    items = []
    if isinstance(body, dict):
        for k in ("results", "data", "posts", "items"):
            if isinstance(body.get(k), list):
                items = body[k]; break
    elif isinstance(body, list):
        items = body
    out = []
    for p in items:
        if not isinstance(p, dict):
            continue
        t = p.get("message") or p.get("text") or p.get("message_rich") or ""
        if isinstance(t, dict):
            t = t.get("text", "")
        out.append(dict(p, text=t))
    return out


def eng(p):
    """Lay like/share/view tu 1 bai (ten truong co the khac nhau)."""
    def pick(*ks):
        for k in ks:
            v = p.get(k)
            if isinstance(v, dict):
                v = v.get("count") or v.get("total_count")
            if v not in (None, ""):
                return v
        return ""
    return (pick("reactions_count", "reaction_count", "likes", "reactions"),
            pick("reshare_count", "shares_count", "share_count", "shares"),
            pick("video_view_count", "views", "view_count", "play_count"))


def head_query(caption, n_words=9, max_chars=80):
    s = norm(caption)
    w = s.split(" ")
    q = " ".join(w[:n_words]) if len(w) > 3 else s[:max_chars]  # Khmer viet lien -> cat theo ky tu
    return q[:max_chars]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key-file", default="~/.rapidapi_key")
    ap.add_argument("--probe", type=int, default=0, help="chi chay N ad dau, luu raw de xem cau truc")
    ap.add_argument("--n-match", type=int, default=10)
    ap.add_argument("--n-nomatch", type=int, default=10)
    ap.add_argument("--max-requests", type=int, default=80)
    ap.add_argument("--days-before", type=int, default=120)
    ap.add_argument("--days-after", type=int, default=3)
    ap.add_argument("--min-cov", type=float, default=0.5)
    ap.add_argument("--search", action="store_true", help="them buoc tim toan Facebook (da thu: kem voi tieng Khmer)")
    ap.add_argument("--details", action="store_true", help="goi /ads/details (da thu: khong co post_id)")
    ap.add_argument("--max-pages", type=int, default=3)
    a = ap.parse_args()
    key = open(os.path.expanduser(a.key_file), encoding="utf-8").read().strip()

    ads = {r["ad_library_id"]: r for r in read_csv(ADS)}
    fin = read_csv(FINAL)
    match = [r for r in fin if r["engagement_trang_thai"] == "Có"]
    nomatch = [r for r in fin if r["engagement_trang_thai"].startswith("Không khớp bài nào (đã tải đủ sâu)")]
    sel = [("da_khop", r) for r in match[:a.n_match]] + [("khong_khop_sau", r) for r in nomatch[:a.n_nomatch]]
    if a.probe:
        sel = sel[:a.probe]

    tag = datetime.datetime.now().strftime("%m%d_%H%M")
    rows, pid_cache = [], {}
    for nhom, r in sel:
        aid = r["ad_library_id"]; ad = ads.get(aid, {})
        pid = ad.get("page_id", ""); start = (ad.get("start_date") or "")[:10]
        cap = ad.get("body_text") or r.get("caption") or ""
        row = dict(nhom=nhom, ad_library_id=aid, page_id=pid, page_name=r["page_name"], ad_start=start,
                   like_cu=r.get("like", ""), share_cu=r.get("share", ""), view_cu=r.get("view", ""), bai_cu=r.get("bai_viet_url", ""))
        if a.details:  # da kiem: KHONG co post_id trong ad details
            http, body = get(key, "/ads/details", {"ad_archive_id": aid, "country": "KH", "page_id": pid}, f"{aid}_details_{tag}", a.max_requests)
            row["details_http"], row["post_refs"] = http, " | ".join(f"{k}={v}" for k, v in find_post_refs(body or {})[:5])
        # 1) page_id Ad Library -> ID ho so ma /page/posts can
        if pid not in pid_cache:
            http, b = get(key, "/page/page_id", {"url": f"https://www.facebook.com/{pid}"}, f"{pid}_pageid_{tag}", a.max_requests)
            pid_cache[pid] = (b or {}).get("page_id", "") if isinstance(b, dict) else ""
        prof = pid_cache[pid]; row["profile_id"] = prof
        # 2) bai cua Page trong cua so ngay, theo cursor
        posts, pages, cursor = [], 0, None
        if prof:
            try:
                d0 = datetime.date.fromisoformat(start)
                win = {"start_date": str(d0 - datetime.timedelta(days=a.days_before)), "end_date": str(d0 + datetime.timedelta(days=a.days_after))}
            except ValueError:
                win = {}
            while pages < a.max_pages:
                params = dict({"page_id": prof}, **win)
                if cursor: params["cursor"] = cursor
                http, b = get(key, "/page/posts", params, f"{aid}_posts_p{pages+1}_{tag}", a.max_requests)
                pages += 1
                if not isinstance(b, dict) or b.get("_skip"):
                    break
                got = posts_from_search(b); posts += got
                p0, sc, kieu = best_match(cap, posts, a.min_cov)
                cursor = b.get("cursor")
                if p0 or not got or not cursor:
                    break
        row["so_trang"], row["so_bai"] = pages, len(posts)
        if posts:
            ts = [int(p["timestamp"]) for p in posts if str(p.get("timestamp", "")).isdigit()]
            row["bai_cu_nhat"] = str(datetime.date.fromtimestamp(min(ts))) if ts else ""
        p0, sc, kieu = best_match(cap, posts, a.min_cov) if posts else (None, 0.0, "khong_co_bai")
        row["khop"], row["score"] = kieu, round(sc, 2)
        if p0:
            row["like_moi"], row["share_moi"], row["view_moi"] = eng(p0)
            row["bai_moi"] = p0.get("url", "")
            row["cach"] = "page_posts"
        # 3) (tuy chon) tim toan Facebook theo dau caption
        if not p0 and a.search and cap:
            q = head_query(cap)
            http3, b3 = get(key, "/search/posts", {"query": q}, f"{aid}_search_{tag}", a.max_requests)
            sp = posts_from_search(b3)
            p1, sc1, k1 = best_match(cap, sp, a.min_cov)
            row["search_n"], row["search_khop"] = len(sp), k1
            if p1:
                row["like_moi"], row["share_moi"], row["view_moi"] = eng(p1)
                row["bai_moi"], row["cach"] = p1.get("url", ""), "search_posts"
        row.setdefault("cach", "khong_tim_thay")
        rows.append(row)
        print(json.dumps({k: row.get(k) for k in ("nhom", "ad_library_id", "ad_start", "so_bai", "bai_cu_nhat", "khop", "cach", "like_moi", "share_moi", "view_moi", "like_cu")}, ensure_ascii=False))
        if N_REQ >= a.max_requests:
            print("Het ngan sach request, dung."); break

    os.makedirs(OUT, exist_ok=True)
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    p = os.path.join(OUT, f"rapidapi_{tag}.csv")
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    from collections import Counter
    print("\nTong request:", N_REQ)
    for g in ("da_khop", "khong_khop_sau"):
        c = Counter(r["cach"] for r in rows if r["nhom"] == g)
        print(g, dict(c))
    print("Da ghi:", p)


if __name__ == "__main__":
    main()
