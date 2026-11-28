# -*- coding: utf-8 -*-
"""Tao bo mau gan nhan angle (bo dap an chuan) tu kho ad.
  - bo quang cao trung caption (cung 1 mau chay nhieu lan) -> moi mau 1 dong
  - chon ~120 mau rai deu theo angle v1 va subcategory (nhan hiem van co mat)
  - 30% danh dau tap 'test' (chi dung kiem tra cuoi), con lai 'dev'
  - KHONG dua nhan AI vao file gan nhan (tranh nguoi gan bi anh huong); nhan AI v1 luu rieng de cham diem
Chay:  python n8n/toi_uu_angle/tao_bo_mau.py [so_mau=120]
"""
import csv, json, os, random, re, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
KHO = os.path.join(HERE, "..", "output", "kho", "ads_master.json")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 120
random.seed(20261127)

ads = json.load(open(KHO, encoding="utf-8"))["ads"]
ads = [a for a in ads if a.get("category") in ("my_pham", "tpcn") and a.get("ai_relevance") != "irrelevant" and a.get("sub_category")]

def khoa(cap):   # caption chuan hoa de nhan ra mau trung
    return re.sub(r"[^\w]+", "", str(cap or "").lower())[:160]

mau = {}
for a in ads:
    mau.setdefault(khoa(a.get("noi_dung")), []).append(a)
dai_dien = [g[0] for g in mau.values() if khoa(g[0].get("noi_dung"))]
print("ad:", len(ads), "| mau khac nhau:", len(dai_dien))

theo_angle = defaultdict(list)
for a in dai_dien:
    theo_angle[a.get("angle") or "khac"].append(a)
# chia chi tieu: moi angle it nhat min(so co, 6), phan con lai theo ty le
chi_tieu = {k: min(len(v), 6) for k, v in theo_angle.items()}
con = N - sum(chi_tieu.values())
tong_du = sum(len(v) - chi_tieu[k] for k, v in theo_angle.items())
for k, v in theo_angle.items():
    if tong_du > 0:
        chi_tieu[k] += round(con * (len(v) - chi_tieu[k]) / tong_du)
chon = []
for k, v in theo_angle.items():
    # rai deu subcategory: lan luot tung sub
    theo_sub = defaultdict(list)
    for a in v:
        theo_sub[a.get("sub_category")].append(a)
    hang = [random.sample(x, len(x)) for x in theo_sub.values()]
    random.shuffle(hang)
    lay = []
    while len(lay) < min(chi_tieu[k], len(v)):
        for h in hang:
            if h and len(lay) < chi_tieu[k]:
                lay.append(h.pop())
    for i, a in enumerate(lay):
        a["_tap"] = "test" if i % 10 in (2, 5, 8) else "dev"   # ~30% test, deu trong tung nhan
    chon += lay
random.shuffle(chon)

sys.path.insert(0, os.path.join(HERE, "..", "workflows"))
from phan_tich_spec import TAXO  # noqa: E402
nhan_sub = {s: l for v in TAXO.values() for _, (_, subs) in v["cat"].items() for s, l in subs.items()}
MEDIA = {"video": "Video", "image": "Ảnh", "carousel": "Carousel"}

out = os.path.join(HERE, "bo_mau_gan_nhan.csv")
with open(out, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["stt", "tap", "ad_id", "link_ad", "page", "subcategory", "dinh_dang", "caption_goc", "ban_dich_tieng_viet",
                "nguoi1_angle_chinh", "nguoi1_angle_phu", "nguoi2_angle_chinh", "nguoi2_angle_phu", "ghi_chu"])
    for i, a in enumerate(chon, 1):
        w.writerow([i, a["_tap"], a["ad_library_id"], a.get("ad_url") or "https://www.facebook.com/ads/library/?id=" + str(a["ad_library_id"]),
                    a.get("page_name", ""), nhan_sub.get(a.get("sub_category"), a.get("sub_category")), MEDIA.get(a.get("media"), a.get("media", "")),
                    a.get("noi_dung", ""), "", "", "", "", "", ""])
# nhan AI v1 luu rieng (de cham diem, khong dua cho nguoi gan)
with open(os.path.join(HERE, "nhan_ai_v1.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["ad_id", "angle_v1", "loai_hook_v1"])
    for a in chon:
        w.writerow([a["ad_library_id"], a.get("angle", ""), a.get("loai_hook", "")])
dem = defaultdict(int)
for a in chon:
    dem[a.get("angle")] += 1
print("da chon:", len(chon), "| test:", sum(a["_tap"] == "test" for a in chon), "| theo angle v1:", dict(dem))
print("OK ->", out)
