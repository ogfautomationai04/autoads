# -*- coding: utf-8 -*-
"""So sanh 2 bo nhan ANGLE theo codebook v3.1 (nhieu nhan):
  1) nhan chinh: dong thuan thô + Cohen's kappa
  2) tap nhan co mat: Jaccard trung binh tren moi ad + ty le ad khop hoan toan
  3) theo tung nhan: kappa co/khong (co mat hay khong), de thay nhan nao on dinh
Chay:  python so_sanh_v2.py nhan_haiku_v2.csv nhan_sonnet_v2.csv
"""
import csv, sys
from collections import Counter

def doc(p):
    return {r["ad_id"].strip(): r for r in csv.DictReader(open(p, encoding="utf-8-sig"))}

def tap(s):
    return {x.strip().upper() for x in s.split(";") if x.strip()}

def kappa(ya, yb):
    n = len(ya)
    if n == 0:
        return float("nan")
    po = sum(x == y for x, y in zip(ya, yb)) / n
    ca, cb = Counter(ya), Counter(yb)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0

a, b = doc(sys.argv[1]), doc(sys.argv[2])
chung = [k for k in a if k in b]
n = len(chung)
ta = {k: a[k]["angle_chinh"].strip().upper() for k in chung}
tb = {k: b[k]["angle_chinh"].strip().upper() for k in chung}
ya, yb = [ta[k] for k in chung], [tb[k] for k in chung]
print(f"Số ad chung: {n}\n")
print("1) NHÃN CHÍNH")
print(f"   Đồng thuận thô: {sum(x == y for x, y in zip(ya, yb)) / n:.0%} | Cohen's kappa: {kappa(ya, yb):.2f}")

print("\n2) TẬP NHÃN CÓ MẶT")
jac = []
khop = 0
for k in chung:
    sa, sb = tap(a[k]["angle_co_mat"]), tap(b[k]["angle_co_mat"])
    u = sa | sb
    jac.append(len(sa & sb) / len(u) if u else 1.0)
    khop += sa == sb
print(f"   Jaccard trung bình: {sum(jac) / n:.2f} | ad có tập nhãn khớp hoàn toàn: {khop}/{n} ({khop / n:.0%})")

print("\n3) TỪNG NHÃN (có mặt hay không, kappa nhị phân)")
tat = sorted({x for k in chung for x in tap(a[k]["angle_co_mat"]) | tap(b[k]["angle_co_mat"])})
for t in tat:
    ka = [t in tap(a[k]["angle_co_mat"]) for k in chung]
    kb = [t in tap(b[k]["angle_co_mat"]) for k in chung]
    print(f"   {t:<10} haiku={sum(ka):>2}  sonnet={sum(kb):>2}  kappa={kappa(ka, kb):.2f}")

print("\nDòng lệch nhãn chính:")
for k in chung:
    if ta[k] != tb[k]:
        print(f"   {k}: haiku={ta[k]} | sonnet={tb[k]}")
