# Test AI loc nganh (my pham / TPCN) tren du lieu SearchAPI da thu thap.
# Chay:  python -X utf8 E:\DASDSDSD\PO\scripts\test_C_ai_filter.py
#   --no-api      chi chay baseline luat don gian (khong can key)
#   --extra N     so ad ngau nhien bo sung (chua co nhan) de uoc tinh ty le loc, mac dinh 70
#   --model ID    mac dinh claude-haiku-5-5
#   --price-in/--price-out  gia USD / 1 trieu token (nhap tu trang gia cua Anthropic) de tinh chi phi/ad
# Key Anthropic duoc hoi luc chay (an), chi gui toi api.anthropic.com, KHONG luu vao file/log.
import argparse, csv, getpass, json, os, random, re, sys, time, urllib.request, urllib.error
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, "evidence")
ADS = os.path.join(EV, "B_searchapi", "ads_B_searchapi.csv")
LAB = os.path.join(EV, "B_searchapi", "verify_sample_checked.csv")
REG = os.path.join(EV, "verify_registry.csv")  # ket qua xac minh ID tren web (tao/cap nhat bang verify_tool.py)
OUT = os.path.join(EV, "C_ai_filter")
os.makedirs(OUT, exist_ok=True)

SYSTEM = """You classify Facebook ads from Cambodia for a market-research team that studies COSMETICS and DIETARY SUPPLEMENTS.
Ad text may be Khmer, Vietnamese or English. Judge ONLY from the fields given. Never invent facts that are not in the text.

relevance (pick exactly one):
- "relevant": the ad promotes a consumer cosmetic / skincare / haircare / body-care product, OR a dietary / health / beauty supplement (collagen, vitamins, probiotics, digestive, joint, slimming supplement...) sold to consumers.
- "borderline": beauty devices or machines, beauty/medical clinics and treatments, perfume, nail products, B2B or wholesale sale of such goods (e.g. Alibaba listings), brand-awareness or event ads from a skincare brand.
- "irrelevant": everything else (cars, travel, electronics, audio, food/drink, clothing, general stores, services...). Words like "serum" or "collagen" used in a non-cosmetic context are irrelevant.

category: "my_pham" | "tpcn" | "khac"
product_group: one of collagen, serum, skincare, lam_trang_da, tri_mun, chong_lao_hoa, cham_soc_toc, cham_soc_co_the, vitamin, probiotic, tieu_hoa, xuong_khop, giam_can, thiet_bi_lam_dep, nuoc_hoa, khac, or null
content_label: one of review, testimonial, gioi_thieu_cong_dung, khuyen_mai, tu_van, su_kien_thuong_hieu, khac
text_quality: "ok" or "suspect" (suspect = empty, a template placeholder like {{...}}, or too short to judge)

Return ONLY one JSON object, no markdown, with exactly these keys:
{"relevance":..., "category":..., "product_group":..., "is_b2b":true|false, "language":"km"|"vi"|"en"|"other",
 "content_label":..., "text_quality":..., "confidence":0.0-1.0, "reason":"<=20 words"}"""

REL = ["relevant", "borderline", "irrelevant"]
LABMAP = {"phu hop": "relevant", "can bien": "borderline", "khong": "irrelevant"}


def read_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


# ---------- baseline luat don gian (khong AI) ----------
POS = re.compile(r"collagen|serum|skincare|skin care|vitamin|probiotic|supplement|whiten|cream|lotion|beauty|kem d|mỹ phẩm|dưỡng da|làm trắng|trị mụn|thực phẩm chức năng|"
                 r"សម្រស់|ស្បែក|អាហារបំប៉ន|ខូឡាជែន|វីតាមីន|សាប៊ូ", re.I)
BLACK = re.compile(r"alibaba", re.I)


def baseline(ad):
    txt = (ad["page_name"] + " " + ad["body_text"])
    if BLACK.search(ad["page_name"]):
        return "exclude"
    return "include" if POS.search(txt) else "exclude"


def metrics(pairs, pos):
    tp = sum(1 for t, p in pairs if t in pos and p in pos)
    fp = sum(1 for t, p in pairs if t not in pos and p in pos)
    fn = sum(1 for t, p in pairs if t in pos and p not in pos)
    tn = sum(1 for t, p in pairs if t not in pos and p not in pos)
    prec = tp / (tp + fp) if tp + fp else float("nan")
    rec = tp / (tp + fn) if tp + fn else float("nan")
    return tp, fp, fn, tn, prec, rec


def build_user(ad):
    dom = ""
    try:
        dom = urlparse(ad["link_url"]).netloc if ad["link_url"] != "N/A" else ""
    except Exception:
        pass
    return json.dumps({"page_name": ad["page_name"], "caption": ad["body_text"][:1200], "cta": ad["cta_text"],
                       "landing_domain": dom or "N/A", "media_type": ad["media_type"]}, ensure_ascii=False)


PROVIDER = {"name": "anthropic", "base": "https://api.deepseek.com"}


def list_models(key, base):
    req = urllib.request.Request(base.rstrip("/") + "/models", headers={"Authorization": "Bearer " + key})
    with urllib.request.urlopen(req, timeout=30) as r:
        return [m.get("id") for m in json.loads(r.read().decode("utf-8")).get("data", [])]


def call(key, model, user, max_tokens=1500):
    if PROVIDER["name"] == "anthropic":
        url = "https://api.anthropic.com/v1/messages"
        body = json.dumps({"model": model, "max_tokens": max_tokens, "temperature": 0, "system": SYSTEM,
                           "messages": [{"role": "user", "content": user}]}).encode("utf-8")
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
    else:  # API tuong thich OpenAI (DeepSeek...)
        url = PROVIDER["base"].rstrip("/") + "/chat/completions"
        body = json.dumps({"model": model, "max_tokens": max_tokens, "temperature": 0, "stream": False,
                           "response_format": {"type": "json_object"},
                           "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]}).encode("utf-8")
        headers = {"Authorization": "Bearer " + key, "content-type": "application/json"}
    req = urllib.request.Request(url, data=body, headers=headers)
    last = None
    for attempt in range(4):
        try:
            t0 = time.time()
            with urllib.request.urlopen(req, timeout=120) as r:
                d = json.loads(r.read().decode("utf-8"))
            d["_ms"] = int((time.time() - t0) * 1000)
            if PROVIDER["name"] != "anthropic":  # chuan hoa ve dang Anthropic de phan con lai dung chung
                c0 = (d.get("choices") or [{}])[0]
                ch = c0.get("message", {})
                u = d.get("usage", {})
                d = {"content": [{"type": "text", "text": ch.get("content") or ""}],
                     "usage": {"input_tokens": u.get("prompt_tokens", 0), "output_tokens": u.get("completion_tokens", 0)},
                     "_ms": d["_ms"], "_finish": c0.get("finish_reason")}
            return d
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")
            last = "HTTP %s: %s" % (e.code, msg[:300])
            if e.code in (429, 500, 502, 503, 529) and attempt < 3:
                time.sleep(2 * (attempt + 1)); continue
            raise RuntimeError(last)
        except Exception as e:
            last = str(e)
            if attempt < 3:
                time.sleep(2 * (attempt + 1)); continue
            raise RuntimeError(last)


def parse_json(text):
    a, b = text.find("{"), text.rfind("}")
    return json.loads(text[a:b + 1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-api", action="store_true")
    ap.add_argument("--extra", type=int, default=70)
    ap.add_argument("--provider", choices=["anthropic", "deepseek"], default="anthropic")
    ap.add_argument("--base-url", default="https://api.deepseek.com")
    ap.add_argument("--model", default=None)
    ap.add_argument("--price-in", type=float, default=None)
    ap.add_argument("--price-out", type=float, default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--key-file", default="",
                    help="doc API key tu file (1 dong) thay vi go tay, vd %%USERPROFILE%%\\.deepseek_key")
    ap.add_argument("--p2-gate", action="store_true",
                    help="coi ad la 'da qua cong' neu ScrapeCreators tim thay (found_p2=Y va page_id khop) trong evidence\\D_scrapecreators\\compare_*.csv, ngoai cac ad verify_status=ok")
    ap.add_argument("--exclude-lang", default="", help="loai ngon ngu doan truoc khi goi AI, vd vi (doan bang ky tu, khong dung AI)")
    ap.add_argument("--allow-unverified", action="store_true",
                    help="CHO PHEP chay ca ad chua xac minh ID tren web (mac dinh: chi chay ad co verify_status=ok)")
    ap.add_argument("--only-category", default="",
                    help="chi xuat them file *_filtered.csv gom ad AI xep vao category nay, vd my_pham,tpcn (file day du van duoc ghi)")
    ap.add_argument("--no-kh-filter", action="store_true",
                    help="TAT bo loc ad tieng Khmer (mac dinh BAT: loai ad landing .vn, ad khong co dau hieu Khmer, ad chi tim ra boi tu khoa da bo - xem kh_filter.py)")
    a = ap.parse_args()

    ads = {r["ad_library_id"]: r for r in read_csv(ADS)}
    lab_rows = read_csv(LAB)
    labeled = []
    for r in lab_rows:
        m = re.search(r"nganh:([a-z ]+?)(?:;|$)", r["ghi_chu"])
        if m and r["ad_library_id"] in ads:
            labeled.append((r["ad_library_id"], LABMAP[m.group(1).strip()]))

    # ----- cong xac minh: chi cho AI chay tren ad da xac nhan ID ton tai tren web -----
    reg = {}
    if os.path.exists(REG):
        reg = {r["ad_library_id"]: (r.get("verify_status") or "").strip().lower() for r in read_csv(REG)}
    okset = {i for i, v in reg.items() if v == "ok"}
    p2n = 0
    if a.p2_gate:
        import glob
        for p in glob.glob(os.path.join(EV, "D_scrapecreators", "compare_*.csv")):
            for r in read_csv(p):
                if r["kind"] == "real" and r["found_p2"] == "Y" and r["page_match"] == "Y" and r["ad_library_id"] in ads:
                    okset.add(r["ad_library_id"]); p2n += 1
    excl = {x.strip() for x in a.exclude_lang.split(",") if x.strip()}
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    banned = set()
    if excl:
        from test_D_scrapecreators import lang_guess
        banned = {i for i in ads if lang_guess(ads[i]) in excl}
    kh_reason = Counter()
    if not a.no_kh_filter:  # bo loc quoc gia that: khong tin tham so country=KH cua nha cung cap
        from kh_filter import kh_status, load_removed_keywords, KEEP
        removed_kw = load_removed_keywords()
        for i, ad in ads.items():
            st = kh_status(ad, removed_kw)[0]
            if st != KEEP:
                banned.add(i); kh_reason[st] += 1
    okset -= banned
    labeled = [(i, l) for i, l in labeled if i not in banned]
    if not a.allow_unverified:
        if not reg and not a.p2_gate:
            sys.exit("Chua co %s. Chay: python -X utf8 scripts\\verify_tool.py seed   (hoac dung --allow-unverified / --p2-gate)" % REG)
        skipped_lab = [i for i, _ in labeled if i not in okset]
        labeled = [(i, l) for i, l in labeled if i in okset]
    else:
        skipped_lab = []
    lines = []
    def out(s=""):
        print(s); lines.append(s)

    out("=== TEST AI LOC NGANH - %s ===" % time.strftime("%Y-%m-%d %H:%M"))
    if a.allow_unverified:
        out("CANH BAO: --allow-unverified, ket qua gom ca ad CHUA xac minh ID tren web.")
    else:
        cnt = Counter(v or "chua_xac_minh" for v in reg.values())
        out("Cong xac minh: chi chay ad verify_status=ok. Registry: " + ", ".join("%s=%d" % kv for kv in sorted(cnt.items())))
        if skipped_lab:
            out("Bo qua %d ad co nhan nhung chua ok: %s" % (len(skipped_lab), ", ".join(skipped_lab)))
        if a.p2_gate:
            out("Cong mo rong --p2-gate: them ad ScrapeCreators tim thay + page khop (%d dong trong compare_*.csv). Tong ad qua cong (sau loc ngon ngu): %d" % (p2n, len(okset)))
    if excl:
        out("Loai ngon ngu (doan bang ky tu): %s" % ",".join(sorted(excl)))
    if a.no_kh_filter:
        out("CANH BAO: --no-kh-filter, KHONG loc ad tieng Khmer (ket qua gom ad .vn / khong co dau hieu Khmer).")
    else:
        out("Bo loc ad tieng Khmer (BAT): " + ", ".join("%s=%d" % kv for kv in sorted(kh_reason.items())) + " -> tong %d/%d ad bi loai" % (sum(kh_reason.values()), len(ads)))
    out("Mau co nhan: %d ad (nhan tham chieu do Claude gan o buoc doi chieu web, CHUA phai nguoi - can Marketing xac nhan)" % len(labeled))
    out("Phan bo nhan: " + ", ".join("%s=%d" % (k, v) for k, v in Counter(l for _, l in labeled).items()))

    # ----- baseline -----
    bp = [(lbl, "relevant" if baseline(ads[i]) == "include" else "irrelevant") for i, lbl in labeled]
    for name, pos in (("nghiem (chi relevant)", {"relevant"}), ("long (relevant+borderline)", {"relevant", "borderline"})):
        tp, fp, fn, tn, pr, rc = metrics(bp, pos)
        out("BASELINE luat tu khoa/blacklist - %s: TP=%d FP=%d FN=%d TN=%d precision=%.2f recall=%.2f" % (name, tp, fp, fn, tn, pr, rc))
    if a.no_api:
        open(os.path.join(OUT, "summary_baseline.txt"), "w", encoding="utf-8").write("\n".join(lines))
        return

    PROVIDER["name"] = a.provider; PROVIDER["base"] = a.base_url
    label = "Anthropic" if a.provider == "anthropic" else "DeepSeek"
    if a.key_file:
        kp = os.path.expandvars(os.path.expanduser(a.key_file))
        if not os.path.exists(kp):
            sys.exit("Khong doc duoc --key-file: %s" % kp)
        key = open(kp, encoding="utf-8").read().strip()
    else:
        key = getpass.getpass("Dan %s API key (chi nhap tai day, khong gui vao chat): " % label).strip()
    if not key:
        sys.exit("Chua co API key.")
    if not a.model:
        if a.provider == "anthropic":
            a.model = "claude-haiku-5-5"
        else:
            try:
                ids = list_models(key, a.base_url)
                print("Cac model tai khoan nay thay duoc: " + ", ".join(ids))
                if len(ids) == 1:
                    a.model = ids[0]
                    print("Tu chon model duy nhat: %s" % a.model)
            except Exception as e:
                print("Khong liet ke duoc model (%s)." % str(e)[:200])
            if not a.model:
                a.model = input("Nhap dung model id muon test (vd flash): ").strip()
    tag = re.sub(r"[^A-Za-z0-9._-]", "_", a.provider + "_" + a.model) + time.strftime("_%m%d_%H%M")  # moi lan chay 1 file rieng, khong de len/khong vuong file dang mo trong Excel
    lines.append("Provider=%s model=%s" % (a.provider, a.model))
    random.seed(7)
    lab_ids = {i for i, _ in labeled}
    pool = [i for i in ads if i not in lab_ids and i not in banned and (a.allow_unverified or i in okset)]
    if not labeled and not pool:
        sys.exit("Khong co ad nao verify_status=ok de chay.")
    extra = random.sample(pool, min(a.extra, len(pool)))
    todo = [(i, dict(labeled).get(i)) for i in [x for x, _ in labeled] + extra]

    def work(item):
        i, lbl = item
        tin = tout = ms = 0
        why = ""
        try:
            for mt in (1500, 4000):  # lan 1 du cho phan lon; neu rong/khong phai JSON thi thu lai voi tran token lon hon
                d = call(key, a.model, build_user(ads[i]), mt)
                u = d.get("usage", {})
                tin += u.get("input_tokens", 0); tout += u.get("output_tokens", 0); ms += d["_ms"]
                txt = "".join(c.get("text", "") for c in d["content"] if c.get("type") == "text")
                try:
                    return i, lbl, parse_json(txt), tin, tout, ms, ""
                except Exception:
                    why = "output rong/khong phai JSON (max_tokens=%d, finish=%s, out_tok=%s, text=%r)" % (mt, d.get("_finish"), u.get("output_tokens"), txt[:80])
            return i, lbl, None, tin, tout, ms, why
        except Exception as e:
            return i, lbl, None, tin, tout, ms, str(e)[:300]

    results = []
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for n, r in enumerate(ex.map(work, todo), 1):
            results.append(r)
            print("[%03d/%d] %s -> %s" % (n, len(todo), r[0], (r[2] or {}).get("relevance", "LOI " + r[6])))

    fields = ["ad_library_id", "page_name", "caption", "label_ref", "ai_relevance", "category", "product_group", "is_b2b", "language",
              "content_label", "text_quality", "confidence", "reason", "in_tok", "out_tok", "ms", "error"]
    with open(os.path.join(OUT, "results_%s.csv" % tag), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, quoting=csv.QUOTE_ALL); w.writerow(fields)
        for i, lbl, j, it, ot, ms, err in results:
            j = j or {}
            w.writerow([i, ads[i]["page_name"], ads[i]["body_text"], lbl or "", j.get("relevance", ""), j.get("category", ""), j.get("product_group", ""),
                        j.get("is_b2b", ""), j.get("language", ""),
                        j.get("content_label", ""), j.get("text_quality", ""), j.get("confidence", ""),
                        j.get("reason", ""), it, ot, ms, err])

    # ----- chi giu ad thuoc nhom ngang (category) can dung -----
    if a.only_category:
        cats = {x.strip() for x in a.only_category.split(",") if x.strip()}
        order = {"relevant": 0, "borderline": 1, "irrelevant": 2}
        sel = [r for r in results if r[2] and r[2].get("category") in cats]
        sel.sort(key=lambda r: (order.get(r[2].get("relevance"), 3), -float(r[2].get("confidence") or 0)))
        fpath = os.path.join(OUT, "results_%s_filtered.csv" % tag)
        with open(fpath, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, quoting=csv.QUOTE_ALL); w.writerow(fields)
            for i, lbl, j, it, ot, ms, err in sel:
                w.writerow([i, ads[i]["page_name"], ads[i]["body_text"], lbl or "", j.get("relevance", ""), j.get("category", ""), j.get("product_group", ""),
                            j.get("is_b2b", ""), j.get("language", ""),
                            j.get("content_label", ""), j.get("text_quality", ""), j.get("confidence", ""),
                            j.get("reason", ""), it, ot, ms, err])
        out("")
        out("--- LOC THEO CATEGORY (%s): giu %d/%d ad da phan loai -> %s" % (",".join(sorted(cats)), len(sel), sum(1 for r in results if r[2]), fpath))
        out("    theo muc phu hop: " + ", ".join("%s=%d" % kv for kv in Counter(r[2].get("relevance") for r in sel).most_common()) +
            " | theo category: " + ", ".join("%s=%d" % kv for kv in Counter(r[2].get("category") for r in sel).most_common()))

    ok = [r for r in results if r[2]]
    fail = len(results) - len(ok)
    out("")
    out("Model: %s | goi: %d | thanh cong: %d | loi/parse: %d" % (a.model, len(results), len(ok), fail))
    if ok:
        ti = sum(r[3] for r in ok) / len(ok); to = sum(r[4] for r in ok) / len(ok); ms = sum(r[5] for r in ok) / len(ok)
        out("Token trung binh/ad: vao=%.0f ra=%.0f | do tre TB=%.1f s" % (ti, to, ms / 1000))
        if a.price_in is not None and a.price_out is not None:
            c = (ti * a.price_in + to * a.price_out) / 1e6
            out("Chi phi uoc tinh: $%.5f/ad  ->  $%.2f / 1.000 ad  (gia nhap: in=%.3f out=%.3f USD/1M token)" % (c, c * 1000, a.price_in, a.price_out))
        else:
            out("(Chua nhap --price-in/--price-out nen chua tinh tien; dung token/ad o tren de tinh theo bang gia hien hanh)")

    lp = [(lbl, (j or {}).get("relevance", "irrelevant")) for i, lbl, j, *_ in results if lbl and j]
    if lp:
        acc = sum(1 for t, p in lp if t == p) / len(lp)
        out("")
        out("--- AI so voi nhan tham chieu (%d ad co nhan) ---" % len(lp))
        out("Chinh xac 3 muc: %.1f%%" % (100 * acc))
        for name, pos in (("nghiem (chi relevant)", {"relevant"}), ("long (relevant+borderline)", {"relevant", "borderline"})):
            tp, fp, fn, tn, pr, rc = metrics(lp, pos)
            out("AI - %s: TP=%d FP=%d FN=%d TN=%d precision=%.2f recall=%.2f" % (name, tp, fp, fn, tn, pr, rc))
        out("Ma tran (hang=nhan tham chieu, cot=AI):  " + "  ".join("%-10s" % c for c in REL))
        for t in REL:
            out("  %-10s " % t + "  ".join("%-10d" % sum(1 for x, p in lp if x == t and p == c) for c in REL))
        out("Khac nhau:")
        for i, lbl, j, *_ in results:
            if lbl and j and j.get("relevance") != lbl:
                out("  %s | %s | ref=%s ai=%s | %s" % (i, ads[i]["page_name"][:30], lbl, j.get("relevance"), j.get("reason")))

    ex_ok = [r for r in ok if not r[1]]
    if ex_ok:
        c = Counter(r[2].get("relevance") for r in ex_ok)
        out("")
        out("--- Mau bo sung chua co nhan (%d ad ngau nhien): ty le AI phan loai ---" % len(ex_ok))
        for k in REL:
            out("  %-10s %3d  (%.1f%%)" % (k, c.get(k, 0), 100 * c.get(k, 0) / len(ex_ok)))
    allc = Counter(r[2].get("text_quality") for r in ok)
    out("text_quality: " + ", ".join("%s=%d" % kv for kv in allc.items()))
    out("language: " + ", ".join("%s=%d" % kv for kv in Counter(r[2].get("language") for r in ok).items()))
    open(os.path.join(OUT, "summary_%s.txt" % tag), "w", encoding="utf-8").write("\n".join(lines))
    out("\nXong. Ket qua o: " + OUT)


if __name__ == "__main__":
    main()
