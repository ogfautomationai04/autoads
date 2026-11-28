# -*- coding: utf-8 -*-
"""Sinh workflow "Chạy lô – tương tác ad Chưa kết luận" tu lay_tuong_tac.json (chay build_workflow.py truoc).
Khac ban hang tuan:
  - chi ad "Chưa kết luận", bo qua ad Puppeteer da cuon trong 1 ngay (moi luot lay 10 Page MOI)
  - KHONG du phong ScrapeCreators: phien loi / checkpoint -> ghi "Chưa kết luận", khong ton credit
  - khong co lich chay
Chay:  python n8n/workflows/build_chay_lo.py
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
wf = json.load(open(os.path.join(HERE, "lay_tuong_tac.json"), encoding="utf-8"))
KHOP = "Khớp bài & đọc tương tác"
PL = "Phiên lỗi? → ScrapeCreators"
NG = "Dùng Puppeteer đăng nhập?"
GHI_DE = {"chi_chua_ket_luan": True, "uu_tien_chua_ket_luan": True, "bo_qua_da_cuon_ngay": 1,
          "nguon_bai": "puppeteer", "puppeteer_so_page_toi_da": 10, "puppeteer_so_lan_cuon_toi_da": 25}

lich = [n["name"] for n in wf["nodes"] if n["type"] == "n8n-nodes-base.scheduleTrigger"]
wf["nodes"] = [n for n in wf["nodes"] if n["name"] not in lich]
for t in lich:
    wf["connections"].pop(t, None)
for n in wf["nodes"]:
    if n["name"] == "Cấu hình":
        code = n["parameters"]["jsCode"]
        n["parameters"]["jsCode"] = ("const __kq = (() => {\n" + code + "\n})();\n"
                                     "Object.assign(__kq[0].json.tuong_tac, " + json.dumps(GHI_DE, ensure_ascii=False) + ");\n"
                                     "return __kq;\n")
    if n["type"] == "n8n-nodes-base.stickyNote" and "Lấy tương tác (hằng tuần)" in n["parameters"].get("content", ""):
        n["parameters"]["content"] = (
            "## Chạy lô – ad \"Chưa kết luận\"\nMỗi lượt 10 Page **mới** (bỏ Page đã cuộn hôm nay), Puppeteer qua Edge thật, "
            "25 lần cuộn/Page, cách ≥ 15 giây.\n**Không dự phòng ScrapeCreators:** phiên lỗi / checkpoint → ghi "
            "\"Chưa kết luận\", không tốn credit. Chạy nhiều lượt bằng `workflows/chay_lo.py`.")
# Nhanh "phien loi" va nhanh "khong dung Puppeteer" -> thang vao Khop (khong qua ScrapeCreators)
den_khop = [{"node": KHOP, "type": "main", "index": 0}]
wf["connections"][PL]["main"][0] = den_khop
wf["connections"][NG]["main"][1] = den_khop
wf.update({"id": "chayLoTuongTac1", "name": "[NGỪNG] Chạy lô – tương tác ad Chưa kết luận", "active": False})
out = os.path.join(HERE, "chay_lo_tuong_tac.json")
json.dump(wf, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("OK ->", out, "| bo:", lich)
