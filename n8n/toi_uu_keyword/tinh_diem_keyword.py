# Cham diem tu khoa tu kho ads_master.json (chi doc, khong goi API, khong ton tien).
# Chay: python toi_uu_keyword/tinh_diem_keyword.py   (tu thu muc n8n)
# Ket qua: keyword_de_xuat.csv (may ghi, de xem) va keyword_chon.csv (nguoi sua cot 'chon' 1/0; lan dau = copy de xuat)
# Chi tu khoa co trang_thai 'da_co_trong_kho' va chon=1 moi vao lan chay (build_workflow.py doc keyword_chon.csv).
import json, csv, collections, datetime, pathlib, sys
sys.stdout.reconfigure(encoding="utf-8")
BASE = pathlib.Path(__file__).resolve().parent.parent
KHO = BASE / "output/kho/ads_master.json"
KW_CSV = BASE.parent / "scripts/keywords.csv"
OUT = BASE / "toi_uu_keyword/keyword_de_xuat.csv"      # may ghi moi lan chay (dung de xem)
CHON = BASE / "toi_uu_keyword/keyword_chon.csv"        # nguoi sua o day (chi tao 1 lan, khong bi ghi de)
REF = datetime.date.today()
W_TY_LE, W_SO, W_GAN = 0.5, 0.3, 0.2          # trong so diem
CAP_SO, CAP_GAN = 30, 10                       # tran de chuan hoa
TOP_N, CHON_MAC_DINH = 30, 20

ads = json.load(open(KHO, encoding="utf-8"))["ads"]
hien_tai = {}
if KW_CSV.exists():
    for r in csv.DictReader(open(KW_CSV, encoding="utf-8")):
        hien_tai[r["keyword"].strip()] = r

def nhom(a):
    # mot ad co the chua nhieu tu khoa (tach bang ' | ')
    return [k.strip() for k in str(a.get("tu_khoa", "")).split("|") if k.strip()]

def ngay_ok(a, so_ngay):
    try:
        return (REF - datetime.date.fromisoformat(a["start_date"])).days <= so_ngay
    except Exception:
        return False

# 1) Tu khoa tim kiem: moi ad tinh cho tung tu khoa no chua
theo_kw = collections.defaultdict(list)
for a in ads:
    for k in nhom(a):
        theo_kw[k].append(a)

def diem(L):
    n = len(L)
    rel = [a for a in L if a.get("ai_relevance") == "relevant"]
    ty = len(rel) / n if n else 0
    gan = sum(1 for a in rel if ngay_ok(a, 60))
    d = 100 * (W_TY_LE * ty + W_SO * min(len(rel) / CAP_SO, 1) + W_GAN * min(gan / CAP_GAN, 1))
    return n, len(rel), round(ty, 2), gan, round(d, 1)

dong = []
for k, L in theo_kw.items():
    n, rel, ty, gan, d = diem(L)
    if rel < 2:          # bo tu co it hon 2 ad phu hop
        continue
    trang = len({a.get("page_name") for a in L if a.get("page_name")})
    cu = hien_tai.get(k)
    dong.append({"keyword": k, "loai": "tu_khoa_hien_tai" if cu else "tu_khoa_moi_trong_kho",
                 "so_ad_chua_tu_khoa": n, "so_ad_phu_hop": rel, "ty_le_phu_hop": ty,
                 "ad_gan_day_60_ngay": gan, "so_trang": trang, "diem": d, "trang_thai": "da_co_trong_kho"})

# 2) Ung vien san pham / thuong hieu lay tu kho (CHUA kiem tra tren Meta, can duyet truoc khi tim)
theo_sp = collections.defaultdict(list)
ten_goc = {}
for a in ads:
    for f in ("ten_san_pham", "thuong_hieu"):
        v = str(a.get(f, "") or "").strip()
        if len(v) >= 3:
            ten_goc.setdefault(v.lower(), v)
            theo_sp[v.lower()].append(a)
da_co = {k.lower() for k in theo_kw}
for kv, L in theo_sp.items():
    v = ten_goc[kv]
    if kv in da_co:
        continue
    n, rel, ty, gan, d = diem(L)
    if rel < 3:
        continue
    trang = len({a.get("page_name") for a in L if a.get("page_name")})
    dong.append({"keyword": v, "loai": "san_pham_de_xuat", "so_ad_chua_tu_khoa": n, "so_ad_phu_hop": rel,
                 "ty_le_phu_hop": ty, "ad_gan_day_60_ngay": gan, "so_trang": trang, "diem": d,
                 "trang_thai": "chua_kiem_tren_meta"})

dong.sort(key=lambda r: (-r["diem"], -r["so_ad_phu_hop"]))
top = dong[:TOP_N]
with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["hang", "chon", "keyword", "loai", "trang_thai", "so_ad_chua_tu_khoa", "so_ad_phu_hop",
                "ty_le_phu_hop", "ad_gan_day_60_ngay", "so_trang", "diem"])
    for i, r in enumerate(top, 1):
        w.writerow([i, 1 if i <= CHON_MAC_DINH else 0, r["keyword"], r["loai"], r["trang_thai"],
                    r["so_ad_chua_tu_khoa"], r["so_ad_phu_hop"], r["ty_le_phu_hop"], r["ad_gan_day_60_ngay"],
                    r["so_trang"], r["diem"]])
print("tong ung vien:", len(dong), "-> ghi", len(top), "dong vao", OUT)
for i, r in enumerate(top, 1):
    print(i, r["keyword"], r["loai"], r["so_ad_phu_hop"], r["ty_le_phu_hop"], r["diem"])
import shutil
if not CHON.exists():
    shutil.copyfile(OUT, CHON)
    print("tao moi", CHON, "- hay sua cot chon trong file nay")
else:
    print("giu nguyen", CHON, "(chua ghi de)")
