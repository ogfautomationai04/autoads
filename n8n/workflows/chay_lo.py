# -*- coding: utf-8 -*-
"""Chay workflow "Chạy lô – tương tác ad Chưa kết luận" nhieu luot lien tiep (moi luot 10 Page moi).
Dung ngay khi: phien dang nhap loi / checkpoint, Edge debug tat, workflow loi, het Page, hoac Page bi chon lai.
Tien do ghi vao n8n/output/kho/chay_lo_log.txt (khong ghi cookie / noi dung bai).
Chay:  python n8n/workflows/chay_lo.py [so_luot=8] [nghi_phut=5]
"""
import datetime, json, os, shutil, subprocess, sys, time, urllib.request
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
KHO = os.path.join(HERE, "..", "output", "kho", "ads_master.json")
LOG = os.path.join(HERE, "..", "output", "kho", "chay_lo_log.txt")
WID = "chayLoTuongTac1"
PUP = "Puppeteer: tải bài Page (đăng nhập)"
KHOP = "Khớp bài & đọc tương tác"
so_luot = int(sys.argv[1]) if len(sys.argv) > 1 else 8
nghi = float(sys.argv[2]) if len(sys.argv) > 2 else 5


def ghi(s):
    line = datetime.datetime.now().strftime("%H:%M:%S ") + s
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line, flush=True)


def dem_kho():
    ads = json.load(open(KHO, encoding="utf-8"))["ads"]
    c = Counter(a.get("engagement_trang_thai") or "Chưa kiểm" for a in ads
                if a.get("category") in ("my_pham", "tpcn") and a.get("ai_relevance") != "irrelevant")
    return dict(c)


def edge_song():
    try:
        urllib.request.urlopen("http://127.0.0.1:9222/json/version", timeout=3).read()
        return True
    except Exception:
        return False


def items(rd, name):
    return [it["json"] for r in rd["runData"].get(name, []) for o in (r.get("data") or {}).get("main", []) for it in (o or [])]


if os.name == "nt":  # giu may khong ngu khi script con chay (gap man / chon Sleep van ngu)
    import ctypes
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
bk = KHO.replace(".json", "_truoc_chay_lo_" + datetime.datetime.now().strftime("%Y%m%d_%H%M") + ".json")
shutil.copy(KHO, bk)
ghi(f"=== BAT DAU {so_luot} luot, nghi {nghi} phut. Sao luu kho: {os.path.basename(bk)}. Kho: {dem_kho()}")
da_chon = set()
for luot in range(1, so_luot + 1):
    if not edge_song():
        ghi("DUNG: Edge debug (cong 9222) khong mo. Chay lai dang_nhap/mo_edge_debug.ps1 roi chay tiep.")
        break
    t0 = time.time()
    env = dict(os.environ, MSYS_NO_PATHCONV="1")
    p = subprocess.run(["docker", "exec", "-e", "N8N_CUSTOM_EXTENSIONS=/opt/n8n-custom-nodes", "-e", "N8N_RUNNERS_BROKER_PORT=5699",
                        "-e", "N8N_DIAGNOSTICS_ENABLED=false", "n8n", "n8n", "execute", "--id", WID, "--rawOutput"],
                       capture_output=True, env=env)
    out = p.stdout.decode("utf-8", "replace")
    i = out.find("\n{")
    if i < 0:
        ghi(f"DUNG: luot {luot} khong co ket qua (exit {p.returncode}): " + p.stderr.decode("utf-8", "replace")[-400:].replace("\n", " "))
        break
    d, _ = json.JSONDecoder().raw_decode(out[i + 1:])
    rd = d["data"]["resultData"] if "data" in d else d["resultData"]
    if rd.get("error"):
        ghi(f"DUNG: luot {luot} loi workflow: {rd['error'].get('message')}")
        break
    pup, khop = items(rd, PUP), items(rd, KHOP)
    phut = round((time.time() - t0) / 60, 1)
    if not pup:
        ghi(f"Luot {luot}: khong con Page nao can chay ({phut} phut). XONG.")
        break
    pages = [str(x.get("page_id")) for x in pup]
    trung = da_chon.intersection(pages)
    da_chon.update(pages)
    for x in pup:
        ghi(f"  Page {x.get('page_id')} | {x.get('pup_trinh_duyet', '')} | {x.get('pup_trang_thai', '')} | dung={x.get('dung', '')} "
            f"| bai={len(x.get('posts') or [])} | cuon={x.get('pup_so_request', '')}")
    kq = Counter(x.get("engagement_trang_thai") for x in khop)
    ghi(f"Luot {luot}/{so_luot} xong ({phut} phut): {len(pages)} Page, {len(khop)} ad -> {dict(kq)}. Kho: {dem_kho()}")
    if any(x.get("phien_loi") for x in pup):
        ghi("DUNG: phien dang nhap loi / checkpoint. Mo Edge debug, kiem tra tai khoan bang tay, KHONG chay tiep tu dong.")
        break
    if trung:
        ghi(f"DUNG: Page bi chon lai {sorted(trung)} -> loc 'da cuon' khong chay, tranh cuon lap.")
        break
    if luot < so_luot:
        time.sleep(nghi * 60)
ghi(f"=== KET THUC. Da chay {len(da_chon)} Page. Kho: {dem_kho()}")
