# -*- coding: utf-8 -*-
"""Cham diem angle cua AI so voi nhan nguoi (bo_mau_gan_nhan.csv).
Nhan nguoi co the ghi bang MA (noi_dau_giai_phap) hoac TEN tieng Viet (Nỗi đau → giải pháp) - deu duoc.

Chay:
  python n8n/toi_uu_angle/danh_gia_angle.py                       # cham AI hien tai (v1, quy doi sang v2)
  python n8n/toi_uu_angle/danh_gia_angle.py du_doan_v2.csv        # cham 1 ban prompt moi (cot: ad_id, angle_chinh[, angle_phu])
  them --tap test  de cham tren tap kiem tra cuoi (mac dinh: dev)
Chi so:
  - Dung chinh (nghiem): angle chinh AI = angle chinh nguoi
  - Dung noi: angle chinh AI nam trong {chinh, phu} cua nguoi
  - Macro-F1: trung binh F1 tung nhan (nhan hiem cung duoc tinh)
  - Kappa nguoi1 vs nguoi2: tran cua bai toan (AI kho vuot muc dong thuan cua nguoi)
"""
import csv, os, sys, unicodedata
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
V2 = {
    "noi_dau_giai_phap": "Nỗi đau → giải pháp", "hua_ket_qua": "Hứa hẹn kết quả cụ thể", "thanh_phan_co_che": "Thành phần, cơ chế",
    "xuat_xu_thuong_hieu": "Xuất xứ, thương hiệu, chính hãng", "an_toan_chung_nhan": "An toàn, chứng nhận",
    "bang_chung_xa_hoi": "Bằng chứng xã hội, review", "chuyen_gia_kol": "Chuyên gia, người nổi tiếng", "uu_dai_gia": "Giá, khuyến mãi",
    "kien_thuc_tu_van": "Kiến thức, tư vấn", "cam_xuc_dip_le": "Cảm xúc, hình mẫu, dịp lễ", "gioi_thieu_san_pham": "Giới thiệu sản phẩm chung", "khac": "Khác",
}
# v1 -> tap nhan v2 tuong ung (ket_qua_cong_dung khong co tuong ung 1-1: tinh dung neu nguoi chon 1 trong 2)
V1_SANG_V2 = {
    "ket_qua_cong_dung": {"hua_ket_qua", "gioi_thieu_san_pham"}, "noi_dau_van_de": {"noi_dau_giai_phap"}, "thanh_phan": {"thanh_phan_co_che"},
    "xuat_xu_uy_tin": {"xuat_xu_thuong_hieu"}, "an_toan_chung_nhan": {"an_toan_chung_nhan"}, "bang_chung_xa_hoi": {"bang_chung_xa_hoi"},
    "chuyen_gia": {"chuyen_gia_kol"}, "uu_dai_gia": {"uu_dai_gia"}, "cam_xuc_tu_tin": {"cam_xuc_dip_le"}, "dip_le_qua_tang": {"cam_xuc_dip_le"}, "khac": {"khac"},
}

def chuan(s):
    s = unicodedata.normalize("NFC", str(s or "")).strip()
    if not s:
        return ""
    if s in V2:
        return s
    t = s.lower()
    for k, v in V2.items():
        if t == v.lower() or t == v.lower().split(",")[0].strip():
            return k
    raise SystemExit(f"Nhãn không có trong danh mục v2: '{s}'. Dùng mã hoặc tên trong ANGLE_V2.md.")

def doc(p):
    return list(csv.DictReader(open(p, encoding="utf-8-sig")))

args = [a for a in sys.argv[1:] if not a.startswith("--")]
tap = sys.argv[sys.argv.index("--tap") + 1] if "--tap" in sys.argv else "dev"
if tap in args:
    args.remove(tap)
nhan = [r for r in doc(os.path.join(HERE, "bo_mau_gan_nhan.csv")) if r["tap"] == tap and r["nguoi1_angle_chinh"].strip()]
if not nhan:
    raise SystemExit(f"Chưa có dòng nào được gán nhãn trong tập '{tap}' (cột nguoi1_angle_chinh trống).")

if args:   # ban du doan moi (v2)
    du = {r["ad_id"]: {chuan(r["angle_chinh"])} for r in doc(args[0])}
    ten = os.path.basename(args[0])
else:      # AI hien tai (v1)
    du = {r["ad_id"]: V1_SANG_V2.get(r["angle_v1"], {"khac"}) for r in doc(os.path.join(HERE, "nhan_ai_v1.csv"))}
    ten = "AI hiện tại (v1, quy đổi sang v2)"

y_nguoi, y_ai, dung, noi, thieu = [], [], 0, 0, 0
for r in nhan:
    c, p = chuan(r["nguoi1_angle_chinh"]), chuan(r["nguoi1_angle_phu"])
    if r["ad_id"] not in du:
        thieu += 1
        continue
    d = du[r["ad_id"]]
    du_doan = c if c in d else sorted(d)[0]   # v1 "ket_qua_cong_dung" tinh dung neu nguoi chon 1 trong 2 nhan tuong ung
    y_nguoi.append(c); y_ai.append(du_doan)
    dung += c in d
    noi += bool(d & {c, p})

n = len(y_nguoi)
nhans = sorted(set(y_nguoi) | set(y_ai))
f1s = []
print(f"\n== {ten} | tập {tap} | {n} ad" + (f" | {thieu} ad thiếu dự đoán" if thieu else ""))
print(f"Đúng angle chính: {dung}/{n} = {dung / n:.0%}   |   Đúng nới (trúng chính hoặc phụ của người): {noi}/{n} = {noi / n:.0%}")
print(f"\n{'Nhãn':<34}{'Người':>6}{'AI':>6}{'Prec':>7}{'Recall':>8}{'F1':>6}")
for k in nhans:
    tp = sum(1 for a, b in zip(y_nguoi, y_ai) if a == b == k)
    so_ai, so_ng = y_ai.count(k), y_nguoi.count(k)
    pr = tp / so_ai if so_ai else 0
    rc = tp / so_ng if so_ng else 0
    f1 = 2 * pr * rc / (pr + rc) if pr + rc else 0
    if so_ng:
        f1s.append(f1)
    print(f"{V2.get(k, k):<34}{so_ng:>6}{so_ai:>6}{pr:>7.0%}{rc:>8.0%}{f1:>6.2f}")
print(f"\nMacro-F1 (trên các nhãn người có dùng): {sum(f1s) / len(f1s):.2f}")
nham = Counter((a, b) for a, b in zip(y_nguoi, y_ai) if a != b)
if nham:
    print("\nNhầm nhiều nhất (người → AI):")
    for (a, b), c in nham.most_common(8):
        print(f"  {c:>3} × {V2.get(a, a)} → {V2.get(b, b)}")

# do dong thuan giua 2 nguoi (Cohen's kappa) tren cac dong ca 2 cung gan
cap = [(chuan(r["nguoi1_angle_chinh"]), chuan(r["nguoi2_angle_chinh"])) for r in doc(os.path.join(HERE, "bo_mau_gan_nhan.csv"))
       if r["nguoi1_angle_chinh"].strip() and r["nguoi2_angle_chinh"].strip()]
if len(cap) >= 10:
    m = len(cap)
    po = sum(a == b for a, b in cap) / m
    c1, c2 = Counter(a for a, _ in cap), Counter(b for _, b in cap)
    pe = sum(c1[k] * c2[k] for k in set(c1) | set(c2)) / (m * m)
    kappa = (po - pe) / (1 - pe) if pe < 1 else 1
    print(f"\nĐồng thuận người 1 – người 2 ({m} ad): khớp {po:.0%}, kappa {kappa:.2f}  (trần của bài toán)")
else:
    print("\n(Chưa đủ 10 dòng có cả 2 người gán để tính độ đồng thuận.)")
