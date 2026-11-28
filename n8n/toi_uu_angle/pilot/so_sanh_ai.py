# -*- coding: utf-8 -*-
"""So sanh 2 bo nhan ANGLE (chinh) tren cung cac ad: dong thuan, Cohen's kappa, danh sach dong lech.
Chay:  python so_sanh_ai.py nhan_haiku.csv nhan_sonnet.csv
"""
import csv, sys
from collections import Counter

def doc(p):
    return {r["ad_id"]: r for r in csv.DictReader(open(p, encoding="utf-8-sig"))}

a, b = doc(sys.argv[1]), doc(sys.argv[2])
chung = [k for k in a if k in b]
ya = [a[k]["angle_chinh"].strip().upper() for k in chung]
yb = [b[k]["angle_chinh"].strip().upper() for k in chung]
n = len(chung)
po = sum(x == y for x, y in zip(ya, yb)) / n
ca, cb = Counter(ya), Counter(yb)
pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
print(f"Số ad chung: {n}")
print(f"Đồng thuận thô (angle chính): {po:.0%}")
print(f"Cohen's kappa: {kappa:.2f}")
print("\nNhãn chính do mỗi bên chọn:")
for k in sorted(set(ca) | set(cb)):
    print(f"  {k:<10} {sys.argv[1][:12]}={ca[k]:<3} {sys.argv[2][:12]}={cb[k]}")
print("\nDòng lệch:")
for k, x, y in zip(chung, ya, yb):
    if x != y:
        print(f"  {k}: {x} vs {y} | cùng nhãn mục phụ? {bool(set(a[k]['angle_co_mat'].split(';')) & set(b[k]['angle_co_mat'].split(';')))}")
