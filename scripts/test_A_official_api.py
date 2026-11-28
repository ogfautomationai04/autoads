# -*- coding: utf-8 -*-
"""Test API CHINH THUC Meta Ad Library (ads_archive) -> dien ket qua A1, A2, A6, A7 trong P1_Bao_cao_kha_thi.md.

Token doc tu file (KHONG in ra man hinh, KHONG ghi vao CSV):  ~/.fb_ads_token  (hoac --token-file)
Chay:
  python scripts/test_A_official_api.py                 # A1, A2, A6, A7 (mac dinh)
  python scripts/test_A_official_api.py --only A1,A2    # chay mot phan
  python scripts/test_A_official_api.py --max-pages 3   # so trang toi da moi tu khoa (A7)

Ket qua: evidence/A_official_api/  (summary_<tag>.txt, ads_<tag>.csv, raw/*.json)
Y nghia: neu API tra ve rat it / rong so voi SearchAPI (692 ad, ~375 ad tieng Khmer) thi
API chinh thuc khong thay the duoc nguon provider (ad thuong mai ngoai EU khong tra ve).
"""
import argparse, csv, json, os, sys, time, datetime
import urllib.parse, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "evidence", "A_official_api")
RAW = os.path.join(OUT, "raw")
GRAPH = "https://graph.facebook.com/{ver}/ads_archive"
FIELDS = ("id,page_id,page_name,ad_creative_bodies,ad_creative_link_titles,ad_delivery_start_time,"
          "ad_delivery_stop_time,ad_snapshot_url,publisher_platforms,languages")
# test A6: ad co nhan minh bach EU (P1 muc 1.x) va Page cua no (tu ads_B_searchapi.csv)
A6_AD_ID, A6_PAGE_ID = "1537307394668091", "111884500869678"


def load_token(path):
    path = os.path.expanduser(path)
    if not os.path.exists(path):
        sys.exit(f"Khong thay token file: {path}\nTao file do (mo bang notepad), dan token vao 1 dong roi luu.")
    return open(path, encoding="utf-8").read().strip()


def call(token, ver, params, tag):
    """Goi ads_archive 1 lan -> (http, json). Token duoc che trong moi thu ghi ra."""
    q = dict(params, access_token=token)
    url = GRAPH.format(ver=ver) + "?" + urllib.parse.urlencode(q)
    for attempt in range(3):  # tu thu lai khi loi mang (timeout/SSL); loi tu Facebook (HTTP 4xx) thi KHONG thu lai
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "poc-client"}), timeout=60) as r:
                http, body = r.status, json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            http = e.code
            try: body = json.loads(e.read().decode("utf-8"))
            except Exception: body = {"error": {"message": "khong doc duoc body"}}
        except Exception as e:
            http, body = 0, {"error": {"message": str(e)[:200]}}
        if http != 0:
            break
        time.sleep(5 * (attempt + 1))
    os.makedirs(RAW, exist_ok=True)
    with open(os.path.join(RAW, f"{tag}.json"), "w", encoding="utf-8") as f:
        json.dump({"http": http, "params": params, "body": body}, f, ensure_ascii=False, indent=1)
    return http, body


def fetch_all(token, ver, base, tag, max_pages):
    """Phan trang theo paging.next (cursor), toi da max_pages trang."""
    rows, p, params, err = [], 0, dict(base), None
    while p < max_pages:
        http, body = call(token, ver, params, f"{tag}_p{p+1}")
        if "error" in body:
            err = body["error"]; break
        rows += body.get("data", [])
        nxt = (body.get("paging") or {}).get("cursors", {}).get("after")
        if not body.get("paging", {}).get("next") or not nxt:
            break
        params = dict(base, after=nxt); p += 1
        time.sleep(1)
    return rows, err


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--token-file", default="~/.fb_ads_token")
    ap.add_argument("--version", default="v21.0")
    ap.add_argument("--only", default="A1,A2,A6,A7")
    ap.add_argument("--max-pages", type=int, default=3)
    a = ap.parse_args()
    todo = set(x.strip().upper() for x in a.only.split(","))
    token = load_token(a.token_file)
    os.makedirs(OUT, exist_ok=True)
    tag = datetime.datetime.now().strftime("%m%d_%H%M")
    lines, all_rows = [], []

    def base(**kw):
        d = {"ad_type": "ALL", "ad_reached_countries": json.dumps(["KH"]),
             "ad_active_status": "ACTIVE", "fields": FIELDS, "limit": 100}
        d.update(kw); return d

    def report(name, rows, err):
        n = len(rows)
        msg = f"{name}: {'LOI ' + json.dumps(err, ensure_ascii=False)[:300] if err else str(n) + ' ad'}"
        print(msg); lines.append(msg)
        for r in rows:
            all_rows.append({"test": name, "id": r.get("id"), "page_id": r.get("page_id"), "page_name": r.get("page_name"),
                             "start": r.get("ad_delivery_start_time"), "snapshot": r.get("ad_snapshot_url"),
                             "body": ((r.get("ad_creative_bodies") or [""])[0] or "")[:200].replace("\n", " ")})

    if "A1" in todo:
        rows, err = fetch_all(token, a.version, base(search_terms="collagen"), f"A1_{tag}", 1)
        report("A1 KH+ACTIVE+'collagen'", rows, err)
    if "A2" in todo:
        rows, err = fetch_all(token, a.version, base(search_terms="ខូឡាជែន"), f"A2_{tag}", 1)
        report("A2 KH+ACTIVE+'ខូឡាជែន'", rows, err)
    if "A6" in todo:
        rows, err = fetch_all(token, a.version, base(search_page_ids=A6_PAGE_ID, ad_active_status="ALL"), f"A6_{tag}", 2)
        hit = any(r.get("id") == A6_AD_ID for r in rows)
        report(f"A6 Page {A6_PAGE_ID} (KH, ALL) co ad {A6_AD_ID}? -> {'CO' if hit else 'KHONG'}", rows, err)
    if "A7" in todo:
        with open(os.path.join(ROOT, "scripts", "keywords.csv"), encoding="utf-8-sig") as f:
            kws = [r["keyword"] for r in csv.DictReader(f) if r.get("active", "1") == "1"]
        total, n_err = {}, 0
        for k in kws:
            rows, err = fetch_all(token, a.version, base(search_terms=k), f"A7_{k}_{tag}", a.max_pages)
            report(f"A7 '{k}' (toi da {a.max_pages} trang x100)", rows, err)
            n_err += 1 if err else 0
            for r in rows: total[r.get("id")] = r
        if n_err == len(kws):
            msg = (f"A7 CHUA KET LUAN: {n_err}/{len(kws)} lenh goi deu LOI (chua co quyen API). "
                   "So 0 o day KHONG phai 'API tra rong'.")
        else:
            msg = (f"A7 TONG ad duy nhat ({len(kws)} tu khoa, ACTIVE, KH): {len(total)} (loi {n_err}/{len(kws)} tu khoa) "
                   "| SearchAPI cung bo tu khoa: 692 (375 ad tieng Khmer sau loc)")
        print(msg); lines.append(msg)

    with open(os.path.join(OUT, f"summary_{tag}.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    if all_rows:
        with open(os.path.join(OUT, f"ads_{tag}.csv"), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys())); w.writeheader(); w.writerows(all_rows)
    print(f"\nDa ghi: {OUT}\\summary_{tag}.txt")


if __name__ == "__main__":
    main()
