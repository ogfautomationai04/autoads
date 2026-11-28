# -*- coding: utf-8 -*-
"""Chuyen dashboard n8n (output/dashboard/dashboard_moi_nhat.html) thanh ban dang len Claude Artifact:
  - bo khung <!doctype>/<html>/<head>/<body> (trinh xem artifact tu boc trang)
  - tach du lieu tung ad ra du_lieu_360.json (> 100 KB), trang fetch() file nay
Ket qua: output/dashboard/artifact/dashboard_360.html + du_lieu_360.json
Chay:  python n8n/workflows/xuat_artifact.py
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "output", "dashboard", "dashboard_moi_nhat.html")
OUT = os.path.join(HERE, "..", "output", "dashboard", "artifact")
os.makedirs(OUT, exist_ok=True)
h = open(SRC, encoding="utf-8").read()

# 1) khung trang
h = re.sub(r'^\s*<!doctype html>\s*<html[^>]*>\s*<head>\s*', "", h, flags=re.I)
h = re.sub(r'<meta charset="utf-8">\s*', "", h)
h = re.sub(r'<meta name="viewport"[^>]*>\s*', "", h)
h = h.replace("</style></head><body>", "</style>", 1)
h = re.sub(r"</body>\s*</html>\s*$", "", h)
assert "<html" not in h[:2000] and "<body" not in h and "<meta" not in h[:2000] and "<title>" in h[:8000], "khung trang chua bo het"

# 2) du lieu -> file rieng
m = re.search(r"<script>window\.D360 = (.*?);window\.CFG360 = (.*?);</script>", h, re.S)
assert m, "khong tim thay du lieu D360"
data = json.loads(m.group(1).replace("\\u003c", "<"))
with open(os.path.join(OUT, "du_lieu_360.json"), "w", encoding="utf-8") as f:
    f.write("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in data) + "\n]\n")
h = h[:m.start()] + "<script>window.CFG360 = " + m.group(2) + ";</script>" + h[m.end():]

# 3) ung dung chay sau khi tai xong du lieu
i = h.rindex("<script>")
j = h.rindex("</script>")
app = h[i + len("<script>"):j]
h = (h[:i] + "<script>\nfetch('du_lieu_360.json').then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })"
     ".then(function (d) { window.D360 = d;\n" + app + "\n}).catch(function () { var a = document.getElementById('app'); if (a) a.innerHTML = "
     "'<p class=\"muted\" style=\"padding:20px\">Không tải được dữ liệu (du_lieu_360.json). Tải lại trang để thử lại.</p>'; });\n</script>" + h[j + len("</script>"):])
open(os.path.join(OUT, "dashboard_360.html"), "w", encoding="utf-8").write(h)
print("OK ->", OUT, "| trang", len(h.encode("utf-8")), "byte | du lieu", len(data), "ad")
