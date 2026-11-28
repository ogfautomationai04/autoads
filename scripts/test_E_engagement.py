# Test phuong an E: lay LUOT TUONG TAC (like / comment / share / view) cho ad bang cach
# khop ad -> bai viet goc tren Page, roi doc reactionCount/commentCount tu API bai viet.
#
# Vi sao phai lam vay: Meta Ad Library KHONG tra like/comment/share cho ad thuong mai.
# Da kiem 799 ban ghi tho cua 2 nha cung cap: impressionsWithIndex = -1/null 100%,
# reachEstimate/spend = null 100%, va payload ad KHONG co post_id.
# => Chi con duong: doc bai viet tren Page (ScrapeCreators /v1/facebook/profile/posts)
#    va khop noi dung voi ad.
#
# Chay:  python -X utf8 scripts\test_E_engagement.py --dry
#        python -X utf8 scripts\test_E_engagement.py --n 20 --pages 5
#   --n N        so ad lay mau (mac dinh 20)
#   --pages K    so trang bai viet toi da moi Page (3 bai/trang, 1 credit/trang; mac dinh 5 = 15 bai)
#   --since DATE chi lay ad co start_date >= DATE (mac dinh 2026-08-01, de bai viet con trong danh sach Page)
#   --min-cov F  nguong 'do phu 3-gram' de coi la khop (mac dinh 0.5)
#   --only-multi chi lay ad thuoc Page co >=2 ad (uoc luong kha nang khop tot hon)
# Key ScrapeCreators nhap luc chay (an), KHONG luu file/log.
#
# Ket qua ghi vao evidence/E_engagement/: raw/ (json), matches_DATE.csv, summary_DATE.txt
# Muc tieu do: TY LE AD KHOP DUOC VOI BAI VIET GOC. Neu ty le nay thap thi phuong an nay khong dung duoc.
import argparse, csv, getpass, json, os, random, re, sys, time, unicodedata, urllib.parse, urllib.request, urllib.error
from difflib import SequenceMatcher
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, "evidence")
ADS = os.path.join(EV, "B_searchapi", "ads_B_searchapi.csv")
OUT = os.path.join(EV, "E_engagement")
RAW = os.path.join(OUT, "raw")
BASE = "https://api.scrapecreators.com/v1/facebook/profile/posts"

# Ky tu trang tri / emoji hay gap dau caption quang cao.
# KHONG dung \w: \w cua Python bo dau phu (combining mark) cua chu Khmer -> pha huy chu Khmer.
# Thay vao do giu lai moi ky tu thuoc nhom L (chu cai, gom ca dau phu) / M (dau phu) / N (so).
def _keep(c):
    return unicodedata.category(c)[0] in "LMN"


def norm(s, limit=None):
    """Chuan hoa de so khop: bo emoji/ky tu trang tri, gop khoang trang, lowercase."""
    s = (s or "").replace("\r", " ").replace("\n", " ")
    s = "".join(c if (_keep(c) or c.isspace()) else " " for c in s)
    s = re.sub(r"\s+", " ", s).strip().lower()
    if limit:
        s = s[:limit]
    return s


def read_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def trigrams(s):
    """Tap 3-gram ky tu. Khong phu thuoc ngon ngu -> dung duoc ca tieng Khmer (viet lien, khong dau cach)."""
    s = re.sub(r"\s+", " ", norm(s))
    return {s[i:i + 3] for i in range(len(s) - 2)} if len(s) >= 3 else set()


def coverage(ad_text, post_text):
    """Ty le 3-gram cua AD xuat hien trong POST.
    Dung 'coverage' thay vi Jaccard: caption o Ad Library thuong bi CAT NGAN hon bai goc,
    nen Jaccard se rat thap du thuc chat la cung mot bai."""
    A, B = trigrams(ad_text), trigrams(post_text)
    if not A or not B:
        return 0.0
    return len(A & B) / len(A)


def lcs_block(a, b):
    """Doan con chung DAI NHAT giua a va b. Tra ve (do_dai, vi_tri_trong_a, doan)."""
    sm = SequenceMatcher(None, a, b, autojunk=False)
    m = sm.find_longest_match(0, len(a), 0, len(b))
    return m.size, m.a, a[m.a:m.a + m.size]


def best_match(ad_text, posts, min_cov, max_offset=15):
    """-> (post, score, kieu_khop).
    kieu: contained | lcs | khop_footer | khong_khop | ad_text_qua_ngan.

    Vi sao phai kiem VI TRI khoi chung (max_offset):
      - Khop THAT: caption ad va bai goc bat dau giong nhau (ad thuong la ban rut gon
        hoac ban sao cua bai), nen khoi chung dai nhat bat dau tu ad[0].
      - Khop GIA: ad va bai chi trung phan FOOTER (ten brand, hotline, dia chi, danh sach
        giai thuong) ma Page lap lai o MOI bai -> khoi chung bat dau o giua ad.
      Da kiem chung tren du lieu that: MILKH khop that bat dau ad[0]; Kohnan ad[145];
      ST DECOR ad[473]; KB PRASAC ad[516]. Cach do tan suat 3-gram KHONG phan biet duoc
      (MILKH 0,95 vs Kohnan 1,00) vi Page dang lai nhieu bai giong nhau.
    """
    n = norm(ad_text)
    if len(n) < 25:
        return None, 0.0, "ad_text_qua_ngan"
    texts = [(p, norm(p.get("text") or "")) for p in posts]
    texts = [(p, t) for p, t in texts if t]
    if not texts:
        return None, 0.0, "khong_khop"

    # 1) Toan bo noi dung ad nam trong bai -> chac chan cung mot bai
    for p, t in texts:
        if n in t:
            return p, 1.0, "contained"

    # 2) Doan chung dai nhat, va phai bat dau tu DAU ad (khong phai footer)
    best_size, best_pos, best_p = 0, 0, None
    for p, t in texts:
        size, pos, _ = lcs_block(n, t)
        if size > best_size:
            best_size, best_pos, best_p = size, pos, p
    ratio = best_size / len(n)
    if ratio >= min_cov:
        if best_pos > max_offset:
            return None, ratio, "khop_footer"
        return best_p, ratio, "lcs"
    return None, ratio, "khong_khop"


def fetch(key, page_id, cursor=None):
    # DUNG 'url', KHONG dung 'pageId': da test 19/19 Page -> pageId tra posts=[] + success=true
    # (van tinh 1 credit) trong khi url tra bai binh thuong. Loi cua nha cung cap.
    q = {"url": "https://www.facebook.com/profile.php?id=%s" % page_id}
    if cursor:
        q["cursor"] = cursor
    url = BASE + "?" + urllib.parse.urlencode(q)
    req = urllib.request.Request(url, headers={"x-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(txt)
        except Exception:
            return e.code, {"_raw": txt[:300]}
    except Exception as e:
        return 0, {"_error": str(e)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--pages", type=int, default=5)
    ap.add_argument("--since", default="2026-08-01")
    ap.add_argument("--min-cov", type=float, default=0.5, help="nguong ti le doan chung dai nhat / do dai ad")
    ap.add_argument("--only-multi", action="store_true")
    ap.add_argument("--page-ids", default="", help="chi chay cac page_id nay (phan cach bang dau phay)")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--newest-first", action="store_true", help="xu ly Page co ad moi nhat truoc")
    ap.add_argument("--include-private", action="store_true",
                    help="van goi API cho Page da biet la RIENG TU (mac dinh bo qua, xem probe_private_pages.py)")
    ap.add_argument("--ad-ids-file", default="",
                    help="CSV co cot ad_library_id: chi kiem cac ad nay (vd evidence\\C_ai_filter\\results_*_filtered.csv). Khi dung thi bo qua --since")
    ap.add_argument("--max-age-days", type=int, default=0,
                    help="chi lay ad co start_date trong N ngay gan day (ad cang moi thi bai viet cang nong, ton it credit/trang)")
    ap.add_argument("--max-credits", type=int, default=0,
                    help="TRAN credit ScrapeCreators cho ca lan chay (0 = khong gioi han). Dat de khong tieu het credit")
    ap.add_argument("--margin-days", type=int, default=7,
                    help="dung tai bai khi bai cu nhat da som hon ngay bat dau ad som nhat cua Page qua N ngay (bai boost thuong dang truoc/tai luc chay ad)")
    ap.add_argument("--key-file", default="",
                    help="doc API key tu file (1 dong) thay vi go tay. Dat o noi KHONG commit, vd %%USERPROFILE%%\\.scrapecreators_key")
    a = ap.parse_args()

    ads = read_csv(ADS)
    if a.ad_ids_file:
        want_ids = {r["ad_library_id"] for r in read_csv(a.ad_ids_file)}
        pool = [r for r in ads if r["ad_library_id"] in want_ids and r["start_date"] != "N/A" and r["body_text"] != "N/A"]
    else:
        pool = [r for r in ads if r["start_date"] != "N/A" and r["start_date"] >= a.since and r["body_text"] != "N/A"]
    if a.max_age_days:
        import datetime
        cutoff = (datetime.date.today() - datetime.timedelta(days=a.max_age_days)).isoformat()
        pool = [r for r in pool if r["start_date"][:10] >= cutoff]
    if a.only_multi:
        pc = Counter(r["page_id"] for r in pool)
        pool = [r for r in pool if pc[r["page_id"]] >= 2]
    if not pool:
        sys.exit("Khong co ad nao thoa dieu kien (--since %s)." % a.since)
    if a.page_ids:
        want = {x.strip() for x in a.page_ids.split(",") if x.strip()}
        pool = [r for r in pool if r["page_id"] in want]
        if not pool:
            sys.exit("Khong co ad nao thuoc cac page_id da chi dinh.")
    rnd = random.Random(a.seed)
    sample = rnd.sample(pool, min(a.n, len(pool)))
    if a.newest_first:  # chạm trần credit thì phần bị bỏ là ad cũ nhất (khó khớp nhất)
        sample.sort(key=lambda r: r["start_date"], reverse=True)
    by_page = defaultdict(list)
    for r in sample:
        by_page[r["page_id"]].append(r)

    # Loc tu dau Page RIENG TU (da tham do bang probe_private_pages.py): khong goi API, ghi ro 'khong doc duoc', khong phai dark post
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    from page_status import private_pages
    priv = set() if a.include_private else private_pages()
    skipped_priv = {pid: rs for pid, rs in by_page.items() if pid in priv}
    for pid in skipped_priv:
        del by_page[pid]
    if skipped_priv:
        print("Bo qua %d Page RIENG TU (%d ad) theo page_status.csv; dung --include-private de goi lai."
              % (len(skipped_priv), sum(len(v) for v in skipped_priv.values())))

    print("Pool: %d ad (start_date >= %s). Mau: %d ad tren %d Page." % (len(pool), a.since, len(sample), len(by_page)))
    print("Credit toi da: %d Page x %d trang = %d credit (~%d bai/Page)."
          % (len(by_page), a.pages, len(by_page) * a.pages, 3 * a.pages))
    if a.dry:
        for pid, rs in list(by_page.items())[:10]:
            print("  page %s (%s): %d ad | %s" % (pid, rs[0]["page_name"][:28], len(rs),
                                                  norm(rs[0]["body_text"], 55)))
        return

    if a.key_file:
        p = os.path.expandvars(os.path.expanduser(a.key_file))
        if not os.path.exists(p):
            sys.exit("Khong doc duoc --key-file: %s" % p)
        key = open(p, encoding="utf-8").read().strip()
    else:
        key = getpass.getpass("Dan ScrapeCreators API key (chi nhap tai day, khong gui vao chat): ").strip()
    if not key:
        sys.exit("Chua co API key.")
    os.makedirs(RAW, exist_ok=True)
    rows, req_count, errs = [], 0, 0
    credit_left = ""
    for pid, rs in skipped_priv.items():
        for r in rs:
            rows.append({"ad_library_id": r["ad_library_id"], "page_id": pid, "page_name": r["page_name"],
                         "ad_start_date": r["start_date"], "keyword": r["keyword"], "media_type": r["media_type"],
                         "posts_on_page_loaded": 0, "paging_stop": "page_rieng_tu_bo_qua", "posts_oldest": "",
                         "match": "khong_doc_duoc_page_rieng_tu", "score": 0.0})

    import datetime as _dt
    spent = 0
    for pid, rs in by_page.items():
        posts, cursor = [], None
        # ngay bat dau ad som nhat cua Page nay -> dung tai bai khi da lui qua moc do (tiet kiem credit)
        min_start_ts = min(int(_dt.datetime.strptime(r["start_date"][:10], "%Y-%m-%d").replace(tzinfo=_dt.timezone.utc).timestamp()) for r in rs)
        stop_reason = "het_trang"
        for _ in range(a.pages):
            if a.max_credits and spent >= a.max_credits:
                stop_reason = "cham_tran_credit"
                break
            st, d = fetch(key, pid, cursor)
            req_count += 1
            try:
                spent += int(d.get("credits_charged") or 1)
            except Exception:
                spent += 1
            credit_left = d.get("credits_remaining", credit_left)
            with open(os.path.join(RAW, "page_%s_p%d.json" % (pid, req_count)), "w", encoding="utf-8") as f:
                json.dump(d, f, ensure_ascii=False, indent=1)
            if d.get("isPrivate") or d.get("account_status") == "private":
                # Page rieng tu: KHONG doc duoc bai -> khong phai 'dark post', khong duoc ket luan 'khong khop'
                stop_reason = "page_rieng_tu"
                break
            if st != 200 or not d.get("success", False):
                errs += 1
                rows.append({"ad_library_id": "(page)", "page_id": pid, "page_name": rs[0]["page_name"],
                             "match": "page_error", "http": st, "note": json.dumps(d, ensure_ascii=False)[:120]})
                break
            got = d.get("posts") or []
            posts += got
            cursor = d.get("cursor")
            if not cursor or not got:
                stop_reason = "het_bai"
                break
            ts_list = [int(p["publishTime"]) for p in posts if str(p.get("publishTime") or "").isdigit()]
            if ts_list and min(ts_list) < min_start_ts - a.margin_days * 86400:
                stop_reason = "da_lui_qua_ngay_ad"
                break
            time.sleep(0.4)
        for r in rs:
            text = r["body_text"] if r["body_text"] != "N/A" else ""
            p, score, kind = best_match(text, posts, a.min_cov)
            if stop_reason == "page_rieng_tu" and not posts:
                p, score, kind = None, 0.0, "khong_doc_duoc_page_rieng_tu"
            rows.append({
                "ad_library_id": r["ad_library_id"], "page_id": pid, "page_name": r["page_name"],
                "ad_start_date": r["start_date"], "keyword": r["keyword"], "media_type": r["media_type"],
                "posts_on_page_loaded": len(posts),
                "paging_stop": stop_reason,
                "posts_oldest": (_dt.datetime.fromtimestamp(min(int(p["publishTime"]) for p in posts if str(p.get("publishTime") or "").isdigit()),
                                                            tz=_dt.timezone.utc).strftime("%Y-%m-%d")
                                 if any(str(p.get("publishTime") or "").isdigit() for p in posts) else ""),
                "match": kind or "khong_khop", "score": round(score, 3),
                "post_id": (p or {}).get("id", ""), "post_url": (p or {}).get("url", ""),
                "post_publish_time": (p or {}).get("publishTime", ""),
                "like_count": (p or {}).get("reactionCount", ""),
                "share_count": (p or {}).get("share_count", ""),
                "view_count": (p or {}).get("videoViewCount", ""),
                "ad_caption_70": norm(text, 70), "post_text_70": norm((p or {}).get("text"), 70),
            })
        print("  page %-18s posts=%-2d ads=%d -> %s" % (pid, len(posts), len(rs),
              ", ".join("%s/%s" % (x["match"], x["score"]) for x in rows[-len(rs):])))

    os.makedirs(OUT, exist_ok=True)
    tag = time.strftime("%m%d_%H%M")
    p_csv = os.path.join(OUT, "matches_%s.csv" % tag)
    with open(p_csv, "w", encoding="utf-8-sig", newline="") as f:
        names = []  # hop cac khoa cua MOI dong (dong loi 'page_error' co khoa khac dong ad) -> khong con ValueError khi ghi
        for r in rows:
            for k in r:
                if k not in names:
                    names.append(k)
        w = csv.DictWriter(f, fieldnames=names, quoting=csv.QUOTE_ALL, restval="")
        w.writeheader(); w.writerows(rows)

    ok = [r for r in rows if r["match"] in ("contained", "lcs")]
    ad_rows = [r for r in rows if r['ad_library_id'] != '(page)']
    loaded = sum(r["posts_on_page_loaded"] for r in ad_rows) if ad_rows else 0
    L = ["=== TEST E (engagement qua bai viet Page) - %s ===" % time.strftime("%Y-%m-%d %H:%M"),
         "Mau: %d ad / %d Page | request: %d | loi: %d | credit con lai: %s"
         % (len(ad_rows), len(by_page), req_count, errs, credit_left)]
    if loaded == 0:
        L += ["", "!!! KHONG LAY DUOC BAI VIET NAO (0 bai tren toan bo %d Page)." % len(by_page),
              "    => KET QUA 0%% KHONG CO Y NGHIA, day la loi goi API chu khong phai ket luan ve du lieu.",
              "    Kiem tra: tham so gui di (phai la 'url', KHONG dung 'pageId'), key con hieu luc, raw/*.json."]
    L += ["",
         "TY LE KHOP AD -> BAI VIET: %d/%d = %.1f%%  (nguong do phu 3-gram %.2f)"
         % (len(ok), len(ad_rows), 100.0 * len(ok) / max(1, len(ad_rows)), a.min_cov),
         "  khop tuyet doi (contained): %d | khop LCS: %d | khop nhung chi la footer: %d | khong khop: %d"
         % (sum(1 for r in rows if r["match"] == "contained"), sum(1 for r in rows if r["match"] == "lcs"),
            sum(1 for r in rows if r["match"] == "khop_footer"),
            sum(1 for r in rows if r["match"] == "khong_khop")),
         "",
         "Engagement doc duoc (chi tinh ad da khop):"]
    for f in ("like_count", "share_count", "view_count"):  # bo comment theo yeu cau 20/11: chi giu like / share / view
        vals = [int(r[f]) for r in ok if str(r[f]).isdigit()]
        L.append("  %-14s co du lieu %d/%d | trung vi %s | min %s | max %s"
                 % (f, len(vals), len(ok), sorted(vals)[len(vals) // 2] if vals else "-",
                    min(vals) if vals else "-", max(vals) if vals else "-"))
    L += ["", "CANH BAO khi doc ket qua:",
          " - Bai viet chi ton tai neu ad la 'boosted post'. Ad tao trong Ads Manager (dark post) KHONG hien tren Page -> khong khop.",
          " - Bai viet da bi xoa/khoa hoac Page dang qua nhieu bai cung lam giam ty le khop.",
          " - reactionCount la tong reaction (like+love+...), khong tach rieng.",
          " - share_count CO trong response thuc te (tai lieu khong ghi), nhung la null o phan lon bai.",
          " - So lieu la tong luy ke tren BAI VIET (organic + paid + cac ad dung chung bai), KHONG phai rieng tung ad.",
          " - Day la du lieu ben thu ba tu thu thap -> van thuoc dieu kien phap ly so 1 trong GO_NO_GO.md.",
          "", "File chi tiet: " + p_csv]
    open(os.path.join(OUT, "summary_%s.txt" % tag), "w", encoding="utf-8").write("\n".join(L))
    print("\n" + "\n".join(L))


if __name__ == "__main__":
    main()
