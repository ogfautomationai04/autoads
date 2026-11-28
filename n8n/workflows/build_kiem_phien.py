# -*- coding: utf-8 -*-
"""Sinh workflow "TEST – Phiên đăng nhập Facebook": kiem Puppeteer trong n8n dung duoc phien da luu.
Phien lay bang dang_nhap/luu_phien_fb.js (ban tu dang nhap tai khoan rieng). Workflow KHONG luu du lieu lan chay
(cookie nam trong file nhi phan cua lan chay), chi tra ve trang thai.
Chay:  python n8n/workflows/build_kiem_phien.py
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "src", "kiem_phien_fb.js"), encoding="utf-8").read()
FILE = "/home/node/.n8n-files/bi_mat/fb_phien.json"

nodes = [
    {"parameters": {}, "name": "Chạy tay", "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1,
     "position": [0, 0], "id": "k01"},
    {"parameters": {"operation": "read", "fileSelector": FILE, "options": {}}, "name": "Đọc phiên đã lưu",
     "type": "n8n-nodes-base.readWriteFile", "typeVersion": 1, "position": [220, 0], "id": "k02",
     "alwaysOutputData": True, "onError": "continueRegularOutput"},
    {"parameters": {"url": "http://192.168.65.254:9222/json/version", "options": {"timeout": 3000}},
     "name": "Tìm Edge debug (máy bạn)", "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2, "position": [330, 200],
     "id": "k05", "executeOnce": True, "alwaysOutputData": True, "onError": "continueRegularOutput"},
    {"parameters": {"operation": "runCustomScript", "scriptCode": src, "options": {"headless": True,
     "browserWSEndpoint": "={{ $('Tìm Edge debug (máy bạn)').first().json.webSocketDebuggerUrl || '' }}"}},
     "name": "Puppeteer: kiểm phiên đăng nhập", "type": "CUSTOM.puppeteer", "typeVersion": 1,
     "position": [440, 0], "id": "k03", "onError": "continueRegularOutput"},
    {"parameters": {"content": "## Kiểm phiên đăng nhập Facebook\n"
                    "1. Cách chính: chạy `n8n\\dang_nhap\\mo_edge_debug.ps1` (Edge thật, hồ sơ tài khoản riêng). "
                    "Dự phòng: `node luu_phien_fb.js` lưu cookie cho Chromium trong Docker.\n"
                    "2. Bấm **Execute workflow**. Kết quả chỉ có trạng thái:\n"
                    "- `da_dang_nhap`: dùng được\n- `phien_het_han`: chạy lại bước 1\n"
                    "- `bi_checkpoint_dung_lai`: DỪNG, tự xử lý xác minh bằng tay\n\n"
                    "Workflow không lưu dữ liệu lượt chạy (cookie không nằm trong tab Executions).",
                    "width": 520, "height": 300, "color": 4},
     "name": "Ghi chú", "type": "n8n-nodes-base.stickyNote", "typeVersion": 1, "position": [-40, -340], "id": "k04"},
]
conn = {"Chạy tay": {"main": [[{"node": "Tìm Edge debug (máy bạn)", "type": "main", "index": 0}]]},
        "Tìm Edge debug (máy bạn)": {"main": [[{"node": "Đọc phiên đã lưu", "type": "main", "index": 0}]]},
        "Đọc phiên đã lưu": {"main": [[{"node": "Puppeteer: kiểm phiên đăng nhập", "type": "main", "index": 0}]]}}
wf = {"id": "kiemPhienFb0001", "name": "TEST – Phiên đăng nhập Facebook", "nodes": nodes, "connections": conn,
      "settings": {"executionOrder": "v1", "saveManualExecutions": False,
                   "saveDataSuccessExecution": "none", "saveDataErrorExecution": "none"},
      "active": False, "pinData": {}}
out = os.path.join(HERE, "kiem_phien_fb.json")
json.dump(wf, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("OK ->", out)
