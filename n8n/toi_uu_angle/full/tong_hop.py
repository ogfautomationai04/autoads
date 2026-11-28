# -*- coding: utf-8 -*-
"""Kiem tu dong va tong hop nhan ANGLE cho 228 creative (6 lo x 2 model), khong can nguoi.
Dau ra:
  full/kiem_tra.txt        : loi cau truc, quote khong khop, nhan ngoai danh muc
  full/tong_hop_angle.csv  : moi creative 1 dong, kem nhan Haiku, Sonnet, dong thuan, co bi danh dau khong
  full/tong_hop_thong_ke.txt: dong thuan tung cap, ty le ad can xem lai
Chay: python tong_hop.py
"""
import csv, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
MA = {"PAIN", "RESULT", "BENEFIT", "INGRED", "SOCIAL", "EXPERT", "TRUST", "OFFER", "EMOTION", "NOINFO"}
ZW = re.compile(r"[​‌‍⁠﻿­]")
def chuan(s):
    return re.sub(r"\s+", "", ZW.sub("", s))

def doc(p):
    return list(csv.DictReader(open(p, encoding="utf-8-sig")))

def tap(s):
    return {x.strip().upper() for x in str(s).split(";") if x.strip()}

def kappa(ya, yb):
    n = len(ya)
    if not n:
        return float("nan")
    po = sum(x == y for x, y in zip(ya, yb)) / n
    ca, cb = Counter(ya), Counter(yb)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0

loi = []
goc = {}
nhan = {"haiku": {}, "sonnet": {}}
for lo in range(1, 7):
    src = doc(os.path.join(HERE, f"lo_{lo:02d}.csv"))
    ids = [r["ad_id"] for r in src]
    cap = {r["ad_id"]: r["caption_goc"] for r in src}
    for r in src:
        goc[r["ad_id"]] = r
    for model in ("haiku", "sonnet"):
        p = os.path.join(HERE, f"nhan_{model}_{lo:02d}.csv")
        if not os.path.exists(p):
            loi.append(f"[{model} lo {lo:02d}] THIEU FILE")
            continue
        rows = doc(p)
        got = [r["ad_id"].strip() for r in rows]
        if sorted(got) != sorted(ids):
            loi.append(f"[{model} lo {lo:02d}] ad_id lệch: thiếu {len(set(ids)-set(got))}, thừa {len(set(got)-set(ids))}, trùng {len(got)-len(set(got))}")
        for r in rows:
            aid = r["ad_id"].strip()
            ch = r["angle_chinh"].strip().upper()
            co = tap(r["angle_co_mat"])
            if ch not in MA:
                loi.append(f"[{model} {aid}] angle_chinh ngoài danh mục: '{ch}'")
            if ch and ch not in co:
                loi.append(f"[{model} {aid}] angle_chinh '{ch}' không nằm trong angle_co_mat")
            bad_ma = co - MA
            if bad_ma:
                loi.append(f"[{model} {aid}] mã lạ trong angle_co_mat: {sorted(bad_ma)}")
            # kiem trich dan: moi "MA: quote" phai co trong caption
            for part in str(r["bang_chung"]).split(" | "):
                if ":" not in part:
                    continue
                m, q = part.split(":", 1)
                m = m.strip().upper()
                if q.strip() and chuan(q) not in chuan(cap.get(aid, "")):
                    loi.append(f"[{model} {aid}] trích không khớp caption ({m}): {q.strip()[:50]}")
                if m not in MA:
                    loi.append(f"[{model} {aid}] mã lạ trong bang_chung: {m}")
            nhan[model][aid] = {"chinh": ch, "co": co, "dd": bool(str(r.get("ghi_chu","")).strip())}

ids_all = sorted(goc)
hang = []
for aid in ids_all:
    h = nhan["haiku"].get(aid)
    s = nhan["sonnet"].get(aid)
    if not h or not s:
        hang.append({"ad_id": aid, "trang_thai": "thiếu một model"})
        continue
    dong = h["chinh"] == s["chinh"]
    jac = len(h["co"] & s["co"]) / len(h["co"] | s["co"]) if (h["co"] | s["co"]) else 1.0
    # quy tac danh dau can xem lai
    can_xem = (not dong) or jac < 0.5 or h["chinh"] in ("NOINFO",) or (s["chinh"] == "NOINFO")
    hang.append({
        "ad_id": aid, "page": goc[aid]["page"], "subcategory": goc[aid]["subcategory"],
        "ad_ids_cung_creative": goc[aid]["ad_ids_cung_creative"],
        "haiku_chinh": h["chinh"], "sonnet_chinh": s["chinh"],
        "haiku_co_mat": ";".join(sorted(h["co"])), "sonnet_co_mat": ";".join(sorted(s["co"])),
        "chinh_dong_thuan": "có" if dong else "không",
        "jaccard": f"{jac:.2f}",
        "nhan_de_dung": h["chinh"] if dong else "",
        "can_xem_lai": "có" if can_xem else "không",
    })
with open(os.path.join(HERE, "tong_hop_angle.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(hang[0].keys()))
    w.writeheader(); w.writerows(hang)

with open(os.path.join(HERE, "kiem_tra.txt"), "w", encoding="utf-8") as f:
    f.write(f"Số lỗi kiểm tự động: {len(loi)}\n")
    for x in loi:
        f.write(x + "\n")

ok = [h for h in hang if "chinh_dong_thuan" in h]
if ok:
    yh = [h["haiku_chinh"] for h in ok]; ys = [h["sonnet_chinh"] for h in ok]
    po = sum(a == b for a, b in zip(yh, ys)) / len(ok)
    jac_tb = sum(float(h["jaccard"]) for h in ok) / len(ok)
    can = sum(h["can_xem_lai"] == "có" for h in ok)
    lines = [
        f"Creative có đủ 2 model: {len(ok)}",
        f"Đồng thuận nhãn chính: {po:.0%} | kappa: {kappa(yh, ys):.2f}",
        f"Jaccard tập nhãn trung bình: {jac_tb:.2f}",
        f"Creative cần xem lại (lệch nhãn chính, Jaccard<0,5 hoặc NOINFO): {can} ({can / len(ok):.0%})",
        "",
        "Phân bố nhãn chính Haiku: " + str(dict(Counter(yh))),
        "Phân bố nhãn chính Sonnet: " + str(dict(Counter(ys))),
        "",
        f"Số lỗi kiểm tự động: {len(loi)} (xem kiem_tra.txt)",
    ]
    open(os.path.join(HERE, "tong_hop_thong_ke.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
