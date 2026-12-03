# -*- coding: utf-8 -*-
"""Sinh 2 workflow n8n tu cac file JS trong src/:
  demo_meta_ads_kh.json  - luong hang ngay: SearchAPI -> loc Khmer -> bo ad da co -> Puppeteer -> AI -> kho/dashboard/Sheets
  nap_du_lieu_poc.json   - nap 375 ad tieng Khmer cua POC 18/11 vao kho (AI, khong ton SearchAPI, khong Puppeteer)

Chay:  python n8n/workflows/build_workflow.py
Import: docker exec n8n n8n import:workflow --input=/home/node/.n8n-files/workflows/<file>.json
"""
import json, os, sys, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(HERE, "src")
sys.path.insert(0, HERE)
from phan_tich_spec import spec_js, field_spec, prompt_bo_sung, JSON_MOI  # noqa: E402  (danh muc 3 cap + truong insight)

# Credential da tao trong n8n (25/11). Gan san de import lai khong mat.
CRED_SEARCHAPI = {"httpBearerAuth": {"id": "VyCyxnxAotPxA6s5", "name": "searchapi"}}
CRED_AI = {"httpBearerAuth": {"id": "2dzE4IvBABVQUf8B", "name": "deepseek"}}
CRED_SC = {"httpHeaderAuth": {"id": "scrapeCreatorsKey1", "name": "scrapecreators"}}  # header x-api-key

BENEFIT_TAGS = ["lam_trang_sang_da", "chong_lao_hoa", "tri_mun_tham", "duong_am", "chong_nang", "se_khit_lo_chan_long",
                "giam_can_dang_dep", "tang_suc_de_khang", "tieu_hoa", "xuong_khop", "dep_da_tu_ben_trong",
                "cham_soc_toc", "phu_khoa_vung_kin", "sinh_ly_noi_tiet", "ngu_ngon_giam_stress", "khac"]

OUT = "/home/node/.n8n-files/demo/"
KHO = "/home/node/.n8n-files/kho/ads_master.json"
TU_KHOA_DIR = "/home/node/.n8n-files/tu_khoa/"
TU_KHOA_FILE = TU_KHOA_DIR + "keyword_chon.json"   # vong lap "Toi uu tu khoa" ghi, Cau hinh doc luc chay
WF_TOI_UU_TU_KHOA = "toiUuTuKhoa0001"
DASH = "/home/node/.n8n-files/dashboard/"
TIM_EDGE = "Tìm Edge debug (máy bạn)"
WS_EDGE = "={{ $('" + TIM_EDGE + "').first().json.webSocketDebuggerUrl || '' }}"
TS = "{{ $('Cấu hình').first().json.bat_dau.replace(/[-:]/g, '').slice(0, 15) }}"


def tu_khoa_chon():
    """Danh sach tu khoa cho lan chay: keyword_chon.csv, cot chon=1 theo thu tu hang.
    Chi lay tu khoa da co trong kho (tu khoa de xuat tu ten san pham chua duoc kiem tren Meta -> khong dua vao)."""
    import csv
    path = os.path.join(HERE, "..", "toi_uu_keyword", "keyword_chon.csv")
    if not os.path.exists(path):   # chua co file chon: dung 11 tu khoa goc
        with open(os.path.join(ROOT, "scripts", "keywords.csv"), encoding="utf-8") as f:
            return [r["keyword"] for r in csv.DictReader(f) if r["active"].strip() == "1"]
    with open(path, encoding="utf-8-sig") as f:
        rows = sorted(csv.DictReader(f), key=lambda r: int(r["hang"]))
    return [r["keyword"] for r in rows if r["chon"].strip() == "1" and r["trang_thai"].strip() in ("da_co_trong_kho", "da_thu_nghiem")]


def js(name):
    s = open(os.path.join(SRC, name), encoding="utf-8").read()
    if "__TU_KHOA__" in s:
        s = s.replace("__TU_KHOA__", json.dumps(tu_khoa_chon(), ensure_ascii=False))
    if "// __CHUAN_HOA_MOI__" in s:   # ham kiem truong insight AI dung chung
        s = s.replace("// __CHUAN_HOA_MOI__", open(os.path.join(SRC, "chuan_hoa_ai_moi.js"), encoding="utf-8").read())
    s = s.replace("__SPEC__", spec_js())
    if "__DASHBOARD_APP__" in s:   # ung dung dashboard 360° chay trong trinh duyet, nhung vao file HTML
        s = s.replace("__DASHBOARD_APP__", json.dumps(open(os.path.join(SRC, "dashboard_app.js"), encoding="utf-8").read(), ensure_ascii=False))
    return s.replace("__PROMPT_BO_SUNG__", json.dumps(prompt_bo_sung(), ensure_ascii=False))


def system_prompt():
    """Prompt POC (scripts/test_C_ai_filter.py) + 3 truong cho bang tong hop: cong_dung, thong_diep_chinh, co_khuyen_mai."""
    spec = importlib.util.spec_from_file_location("tc", os.path.join(ROOT, "scripts", "test_C_ai_filter.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    base = m.SYSTEM
    cut = base.index("Return ONLY one JSON object")
    extra = ("cong_dung: list of 0-3 benefit tags CLAIMED in the ad, chosen only from: " + ", ".join(BENEFIT_TAGS) +
             ". Empty list if the ad claims no benefit.\n"
             "thong_diep_chinh: the ad's main selling message written in VIETNAMESE, <=15 words, faithful to the text "
             "(translate Khmer/English; do not add claims that are not in the ad).\n"
             "co_khuyen_mai: true if the ad mentions a discount, price cut, gift, free shipping or limited-time offer.\n"
             "For ads with category my_pham or tpcn ALSO fill the fields below (category khac: sub_category null, lists empty):\n"
             + field_spec() + "\n")
    tail = ('Return ONLY one JSON object, no markdown, with exactly these keys:\n'
            '{"relevance":..., "category":..., "product_group":..., "is_b2b":true|false, "language":"km"|"vi"|"en"|"other",\n'
            ' "content_label":..., "text_quality":..., "confidence":0.0-1.0, "reason":"<=20 words",\n'
            ' "cong_dung":[...], "thong_diep_chinh":"...", "co_khuyen_mai":true|false,\n ' + JSON_MOI + '}')
    return base[:cut] + extra + tail


def if_cond(cid, left, op, right=None, typ="string", single=False):
    o = {"type": typ, "operation": op}
    if single:
        o["singleValue"] = True
    c = {"id": cid, "leftValue": left, "operator": o}
    c["rightValue"] = right if right is not None else ""
    return {"conditions": {"options": {"caseSensitive": True, "typeValidation": "loose", "version": 2},
                           "conditions": [c], "combinator": "and"}, "options": {}}


class WF:
    def __init__(self):
        self.nodes, self.conn = [], {}

    def node(self, name, typ, ver, x, y, params=None, **extra):
        n = {"parameters": params or {}, "name": name, "type": typ, "typeVersion": ver, "position": [x, y],
             "id": "n%02d" % (len(self.nodes) + 1)}
        n.update(extra)
        self.nodes.append(n)
        return name

    def code(self, name, x, y, src, **extra):
        return self.node(name, "n8n-nodes-base.code", 2, x, y, {"jsCode": src}, **extra)

    def link(self, a, b, out=0, inp=0):
        self.conn.setdefault(a, {"main": []})
        while len(self.conn[a]["main"]) <= out:
            self.conn[a]["main"].append([])
        self.conn[a]["main"][out].append({"node": b, "type": "main", "index": inp})

    def note(self, text, x, y, w, h, color=7):
        self.node("Ghi chú %d" % (len(self.nodes) + 1), "n8n-nodes-base.stickyNote", 1, x, y,
                  {"content": text, "width": w, "height": h, "color": color})

    def write_file(self, name, x, y, path_expr):
        return self.node(name, "n8n-nodes-base.readWriteFile", 1, x, y,
                         {"operation": "write", "fileName": path_expr, "options": {}})

    def to_csv(self, name, x, y):
        return self.node(name, "n8n-nodes-base.convertToFile", 1.1, x, y, {"operation": "csv", "options": {}})

    def http_google(self, name, x, y, method, url, body=None):
        p = {"method": method, "url": url, "authentication": "predefinedCredentialType",
             "nodeCredentialType": "googleSheetsOAuth2Api", "options": {"timeout": 60000}}
        if body:
            p.update({"sendBody": True, "specifyBody": "json", "jsonBody": body})
        return self.node(name, "n8n-nodes-base.httpRequest", 4.2, x, y, p, retryOnFail=True, maxTries=2, waitBetweenTries=3000)

    def dump(self, wid, name, fname, khong_luu_du_lieu=False):
        settings = {"executionOrder": "v1", "saveManualExecutions": True}
        if khong_luu_du_lieu:   # key nhap tu form nam trong du lieu lan chay -> khong luu lich su lan chay
            settings.update({"saveManualExecutions": False, "saveDataSuccessExecution": "none",
                             "saveDataErrorExecution": "none", "saveExecutionProgress": False})
        if KHONG_KEY:   # server khong giu credential: bo tham chieu de workflow van bat duoc (goi API se loi 401, node co onError thi bo qua)
            for n in self.nodes:
                cred = (n.get("credentials") or {}).get("httpBearerAuth")
                if cred and cred["name"] in KEY_THEO_CRED:
                    n["parameters"]["authentication"] = "none"
                    n["parameters"].pop("genericAuthType", None)
                    del n["credentials"]
        wf = {"id": wid, "name": name, "nodes": self.nodes, "connections": self.conn,
              "settings": settings, "active": False, "pinData": {}}
        out = os.path.join(HERE, fname)
        json.dump(wf, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("OK ->", out, "| nodes:", len(self.nodes))


# ---------- khoi dung chung ----------
def doc_kho(w, x, y, after):
    r = w.node("Đọc kho ad", "n8n-nodes-base.readWriteFile", 1, x, y,
               {"operation": "read", "fileSelector": KHO, "options": {}},
               alwaysOutputData=True, onError="continueRegularOutput")
    k = w.code("Kho hiện tại", x + 220, y, js("kho_hien_tai.js"))
    w.link(after, r); w.link(r, k)
    return k


def doc_tu_khoa(w, x, y):
    """Doc keyword_chon.json (do vong lap tu khoa ghi). Chua co file -> Cau hinh dung danh sach luc build."""
    return w.node("Đọc từ khoá đã chọn", "n8n-nodes-base.readWriteFile", 1, x, y,
                  {"operation": "read", "fileSelector": TU_KHOA_FILE, "options": {}},
                  alwaysOutputData=True, onError="continueRegularOutput")


FORM_TU_KHOA_PATH = "chon-tu-khoa"
# Ban tren server: N8N_PUBLIC_URL=https://n8n.ogfs.asia N8N_FORM_AUTH=1 python build_workflow.py
FORM_TU_KHOA_URL = os.environ.get("N8N_PUBLIC_URL", "http://localhost:5678").rstrip("/") + "/form/" + FORM_TU_KHOA_PATH
FORM_AUTH = os.environ.get("N8N_FORM_AUTH") == "1"   # form public -> bat buoc dang nhap (credential Basic Auth tao trong n8n)
KHONG_KEY = os.environ.get("N8N_KHONG_KEY") == "1"   # server khong luu key (n8n.ogfs.asia): bo tham chieu credential searchapi/deepseek

# Chay quet tu dashboard: nguoi chay nhap key vao form, key khong luu thanh credential
WF_CHAY_QUET = "chayQuetNhapKey1"
FORM_CHAY_PATH = "chay-quet"
FORM_KEY_NODE = "Enter API keys to run"   # src/cau_hinh.js doc base URL / model tu node nay (cung ten)
KEY_THEO_CRED = {"searchapi": "SearchAPI key", "deepseek": "AI API key"}
AI_BASE_LUA_CHON = ["Relay api.vilao.ai/v1 (default)", "DeepSeek official (api.deepseek.com)", "Custom (enter below)"]
# Ten model nam truoc dau " — " (cau_hinh.js cat lay phan nay)
AI_MODEL_LUA_CHON = ["Auto — best default for the selected base URL",
                     "deepseek-v4.1-flash — relay default, fast and cheap",
                     "deepseek-chat — DeepSeek official, general",
                     "deepseek-reasoner — DeepSeek official, slower, more tokens",
                     "Custom — enter below"]


def dung_key_tu_form(w):
    """Doi moi node HTTP dung credential searchapi/deepseek sang header Authorization lay tu form (khong dung credential)."""
    for n in w.nodes:
        cred = (n.get("credentials") or {}).get("httpBearerAuth")
        if n["type"] != "n8n-nodes-base.httpRequest" or not cred or cred["name"] not in KEY_THEO_CRED:
            continue
        field = KEY_THEO_CRED[cred["name"]]
        p = n["parameters"]
        p["authentication"] = "none"
        p.pop("genericAuthType", None)
        p["sendHeaders"] = True
        p["headerParameters"] = {"parameters": [{"name": "Authorization",
            "value": "={{ 'Bearer ' + String($('" + FORM_KEY_NODE + "').first().json['" + field + "'] || '').trim() }}"}]}
        del n["credentials"]
WF_FORM_TU_KHOA = "formChonTuKhoa1"


def vong_lap_tu_khoa(w, src, x, y, kho_node):
    """Cham diem tu khoa -> may ghi san top 20 + ban de xuat moi nhat. Nguoi chon bang form tick o workflow 'Form chọn từ khoá'."""
    cd = w.code("Chấm điểm từ khoá", x, y, js("tu_khoa_cham_diem.js").replace("__KHO_NODE__", kho_node))
    if src:
        w.link(src, cd)
    # (1) may ghi ngay top 20 -> luot sau luon co danh sach, ke ca khi khong ai mo form
    md = w.code("Máy chọn sẵn top 20", x + 220, y - 160,
                "const d = $input.first().json;\nreturn [{ json: { tu_khoa: d.mac_dinh, nguon: 'may_top20', luc: d.luc,\n"
                "  link_form: '" + FORM_TU_KHOA_URL + "' } }];")
    w.link(cd, md)
    j1 = w.node("JSON top 20", "n8n-nodes-base.convertToFile", 1.1, x + 440, y - 160, {"operation": "toJson", "mode": "once", "options": {"format": True}})
    f1 = w.write_file("Ghi keyword_chon.json (máy)", x + 660, y - 160, TU_KHOA_FILE)
    w.link(md, j1); w.link(j1, f1)
    # (2) tim tu khoa CHUNG moi: AI doc mau caption -> goi y; code dem bang chung trong kho (may khong tu chon)
    tm = w.code("Tìm từ khoá mới", x + 220, y + 40, js("tu_khoa_moi_hoi.js").replace("__KHO_NODE__", kho_node))
    ai = w.node("DeepSeek: gợi ý từ mới", "n8n-nodes-base.httpRequest", 4.2, x + 440, y + 40, {
        "method": "POST", "url": "={{ $('Cấu hình').first().json.ai_base_url }}/chat/completions",
        "authentication": "genericCredentialType", "genericAuthType": "httpBearerAuth",
        "sendBody": True, "specifyBody": "json", "jsonBody": "={{ JSON.stringify($json.ai_body) }}",
        "options": {"timeout": 120000}}, credentials=CRED_AI, retryOnFail=True, maxTries=2, waitBetweenTries=5000,
        onError="continueRegularOutput")
    km = w.code("Kiểm từ khoá mới", x + 660, y + 40, js("tu_khoa_moi_kiem.js").replace("__KHO_NODE__", kho_node))
    w.link(cd, tm); w.link(tm, ai); w.link(ai, km)
    # (3) ban de xuat: moi nhat (form doc) + theo luot (doi chieu)
    j2 = w.node("JSON đề xuất", "n8n-nodes-base.convertToFile", 1.1, x + 880, y + 40, {"operation": "toJson", "mode": "once", "options": {"format": True}})
    f2 = w.write_file("Ghi de_xuat_moi_nhat.json", x + 1100, y - 20, TU_KHOA_DIR + "de_xuat_moi_nhat.json")
    f3 = w.write_file("Lưu đề xuất theo lượt", x + 1100, y + 120, "=" + TU_KHOA_DIR + "de_xuat_" + TS + ".json")
    w.link(km, j2); w.link(j2, f2); w.link(j2, f3)


def tao_prompt_ai(w, x, y, batching=False):
    tp = w.code("Tạo prompt AI", x, y, js("tao_prompt.js").replace("__SYSTEM_PROMPT__", json.dumps(system_prompt(), ensure_ascii=False)))
    opts = {"timeout": 120000}
    if batching:
        opts["batching"] = {"batch": {"batchSize": 5, "batchInterval": 1000}}
    ai = w.node("DeepSeek: phân loại", "n8n-nodes-base.httpRequest", 4.2, x + 220, y, {
        "method": "POST", "url": "={{ $('Cấu hình').first().json.ai_base_url }}/chat/completions",
        "authentication": "genericCredentialType", "genericAuthType": "httpBearerAuth",
        "sendBody": True, "specifyBody": "json", "jsonBody": "={{ JSON.stringify($json.ai_body) }}",
        "options": opts}, credentials=CRED_AI, retryOnFail=True, maxTries=3, waitBetweenTries=5000,
        onError="continueRegularOutput")
    da = w.code("Đọc kết quả AI", x + 440, y, js("doc_ai.js"))
    w.link(tp, ai); w.link(ai, da)
    return tp, da


def kho_dashboard_sheets(w, src, x, y, gop_js="gop_kho.js", gop_name="Gộp vào kho"):
    """Gop vao kho -> luu kho; tong hop -> dashboard HTML; Google Sheets (chi khi co google_sheet_id)."""
    g = w.code(gop_name, x, y, js(gop_js))
    w.link(src, g)
    # luu kho (1 object JSON)
    cj = w.node("JSON kho", "n8n-nodes-base.convertToFile", 1.1, x + 220, y - 140,
                {"operation": "toJson", "mode": "each", "options": {"format": True}})
    wk = w.write_file("Lưu kho ads_master.json", x + 440, y - 140, KHO)
    w.link(g, cj); w.link(cj, wk)
    # tong hop -> dashboard
    th = w.code("Tổng hợp", x + 220, y, js("tong_hop.js"))
    w.link(g, th)
    db = w.code("Dựng dashboard HTML", x + 440, y, js("dashboard.js"))
    w.link(th, db)
    ct = w.node("File dashboard", "n8n-nodes-base.convertToFile", 1.1, x + 660, y,
                {"operation": "toText", "sourceProperty": "html", "options": {"fileName": "dashboard.html"}})
    w.link(db, ct)
    w1 = w.write_file("Lưu dashboard_moi_nhat.html", x + 880, y - 60, DASH + "dashboard_moi_nhat.html")
    w2 = w.write_file("Lưu dashboard theo ngày", x + 880, y + 60, "=" + DASH + "{{ $('Dựng dashboard HTML').first().json.ten_file }}")
    w.link(ct, w1); w.link(ct, w2)
    # Google Sheets
    gs = w.node("Có Google Sheet?", "n8n-nodes-base.if", 2.2, x + 440, y + 200,
                if_cond("g1", "={{ $('Cấu hình').first().json.google_sheet_id }}", "notEmpty", typ="string", single=True))
    w.link(th, gs)
    SID = "{{ $('Cấu hình').first().json.google_sheet_id }}"
    meta = w.http_google("Sheets: đọc danh sách tab", x + 660, y + 200, "GET",
                         "=https://sheets.googleapis.com/v4/spreadsheets/" + SID + "?fields=sheets.properties.title")
    w.link(gs, meta, out=0)
    sd = w.code("Dữ liệu Google Sheets", x + 880, y + 200, js("sheets_du_lieu.js"))
    w.link(meta, sd)
    thieu = w.node("Thiếu tab?", "n8n-nodes-base.if", 2.2, x + 1100, y + 200,
                   if_cond("g2", "={{ $json.tab_thieu.length }}", "gt", 0, typ="number"))
    w.link(sd, thieu)
    add = w.http_google("Sheets: tạo tab thiếu", x + 1320, y + 140, "POST",
                        "=https://sheets.googleapis.com/v4/spreadsheets/" + SID + ":batchUpdate",
                        "={{ JSON.stringify({ requests: $('Dữ liệu Google Sheets').first().json.tab_thieu }) }}")
    w.link(thieu, add, out=0)
    clr = w.http_google("Sheets: xoá dữ liệu cũ", x + 1540, y + 200, "POST",
                        "=https://sheets.googleapis.com/v4/spreadsheets/" + SID + "/values:batchClear",
                        "={{ JSON.stringify($('Dữ liệu Google Sheets').first().json.clear) }}")
    w.link(add, clr); w.link(thieu, clr, out=1)
    upd = w.http_google("Sheets: ghi dữ liệu", x + 1760, y + 200, "POST",
                        "=https://sheets.googleapis.com/v4/spreadsheets/" + SID + "/values:batchUpdate",
                        "={{ JSON.stringify($('Dữ liệu Google Sheets').first().json.update) }}")
    w.link(clr, upd)
    return g


# =================== 1. WORKFLOW DEMO (HANG NGAY) ===================
def build_demo(form_key=False):
    w = WF()
    if form_key:
        t1 = w.node(FORM_KEY_NODE, "n8n-nodes-base.formTrigger", 2.2, 0, 380, {
            "formTitle": "Run ad scan",
            "formDescription": "Enter your API keys to run the full pipeline: find ads (SearchAPI) → check ad IDs → AI classification → ad store → dashboard → keyword suggestions. "
                               "Keys are used for this run only and are NOT stored. One run takes about 25 minutes; do not start a second run before the first one finishes.",
            "formFields": {"values": [
                {"fieldLabel": "SearchAPI key", "fieldType": "password", "requiredField": True},
                {"fieldLabel": "AI API key", "fieldType": "password", "requiredField": True},
                {"fieldLabel": "AI base URL", "fieldType": "dropdown", "requiredField": True,
                 "fieldOptions": {"values": [{"option": o} for o in AI_BASE_LUA_CHON]}},
                {"fieldLabel": "Custom AI base URL", "placeholder": "https://your-provider.example/v1 (only for Custom, https only)",
                 "requiredField": False},
                {"fieldLabel": "AI model", "fieldType": "dropdown", "requiredField": True,
                 "fieldOptions": {"values": [{"option": o} for o in AI_MODEL_LUA_CHON]}},
                {"fieldLabel": "Custom AI model", "placeholder": "e.g. deepseek/deepseek-chat (only for Custom)",
                 "requiredField": False}]},
            "responseMode": "onReceived",
            "options": {"path": FORM_CHAY_PATH, "buttonLabel": "Run",
                        "respondWithOptions": {"values": {"formSubmittedText":
                            "Scan started (about 25 minutes). Reload the dashboard afterwards to see the new data."}}}},
            webhookId="c2a3b4c5-6d7e-4f80-9a1b-chayquetkey01")
        triggers = [t1]
    else:
        t1 = w.node("Chạy tay", "n8n-nodes-base.manualTrigger", 1, 0, 300)
        t2 = w.node("Lịch hằng ngày 07:00 (chưa bật)", "n8n-nodes-base.scheduleTrigger", 1.2, 0, 480,
                    {"rule": {"interval": [{"field": "days", "triggerAtHour": 7}]}})
        triggers = [t1, t2]
    dtk = doc_tu_khoa(w, 110, 560)
    cfg = w.code("Cấu hình", 220, 380, js("cau_hinh.js"))
    for t in triggers:
        w.link(t, dtk)
    w.link(dtk, cfg)
    kho = doc_kho(w, 440, 380, cfg)
    kw = w.code("Tách từ khoá", 880, 380,
                "const c = $('Cấu hình').first().json;\nreturn c.tu_khoa.map((k) => ({ json: { keyword: k, country: c.country } }));")
    w.link(kho, kw)
    sa = w.node("SearchAPI: tìm ad", "n8n-nodes-base.httpRequest", 4.2, 1100, 380, {
        "url": "https://www.searchapi.io/api/v1/search",
        "authentication": "genericCredentialType", "genericAuthType": "httpBearerAuth",
        "sendQuery": True,
        "queryParameters": {"parameters": [
            {"name": "engine", "value": "meta_ad_library"},
            {"name": "q", "value": "={{ $json.keyword }}"},
            {"name": "country", "value": "={{ $json.country }}"},
            {"name": "active_status", "value": "active"},
            {"name": "ad_type", "value": "all"},
            {"name": "sort_by", "value": "={{ $('Cấu hình').first().json.sap_xep }}"},
            {"name": "start_date", "value": "={{ $('Cấu hình').first().json.tu_ngay }}"}]},
        "options": {"batching": {"batch": {"batchSize": 1, "batchInterval": 1000}}, "timeout": 90000,
                    "pagination": {"pagination": {
                        "paginationMode": "updateAParameterInEachRequest",
                        "parameters": {"parameters": [{"type": "qs", "name": "next_page_token",
                                                       "value": "={{ $response.body.pagination.next_page_token }}"}]},
                        "paginationCompleteWhen": "other",
                        "completeExpression": "={{ !($response.body.pagination && $response.body.pagination.next_page_token) }}",
                        "limitPagesFetched": True,
                        "maxRequests": "={{ $('Cấu hình').first().json.so_trang_toi_da }}",
                        "requestInterval": 1000}}}},
        credentials=CRED_SEARCHAPI, retryOnFail=True, maxTries=3, waitBetweenTries=5000)
    w.link(kw, sa)
    ch = w.code("Chuẩn hoá ad", 1320, 380, js("chuan_hoa_ad.js"))
    w.link(sa, ch)
    kh = w.code("Lọc ad tiếng Khmer", 1540, 380, js("loc_khmer.js"), alwaysOutputData=True)
    w.link(ch, kh)
    bo = w.code("Bỏ ad đã có trong kho", 1760, 380, js("bo_ad_da_co.js"), alwaysOutputData=True)
    w.link(kh, bo)
    lim = w.code("Giới hạn số ID (≤100)", 1980, 380, js("gioi_han.js"))
    w.link(bo, lim)

    loop = w.node("Lặp từng ad (tuần tự)", "n8n-nodes-base.splitInBatches", 3, 2200, 380, {"options": {}})
    w.link(lim, loop)
    pup = w.node("Puppeteer: kiểm ID & Campuchia", "CUSTOM.puppeteer", 1, 2440, 560, {
        "operation": "runCustomScript", "scriptCode": js("puppeteer_check.js"), "options": {"headless": True}})
    w.link(loop, pup, out=1)
    blk = w.node("Bị Meta chặn?", "n8n-nodes-base.if", 2.2, 2660, 560,
                 if_cond("c1", "={{ $json.blocked }}", "true", typ="boolean", single=True))
    w.link(pup, blk)
    okq = w.node("ID còn trên Ad Library?", "n8n-nodes-base.if", 2.2, 2880, 660,
                 if_cond("c2", "={{ $json.verify_status }}", "equals", "ok"))
    w.link(blk, okq, out=1)
    tp, da = tao_prompt_ai(w, 3100, 580)
    w.link(okq, tp, out=0)
    wait = w.node("Chờ 15 giây", "n8n-nodes-base.wait", 1.1, 3760, 740,
                  {"amount": "={{ ['bo_qua_do_bi_chan', 'khong_co_ad_moi'].includes($json.verify_status) ? 1 : 15 }}", "unit": "seconds"},
                  webhookId="5b0c1f6e-7a3d-4b51-9b0a-demo0000wait")
    w.link(da, wait); w.link(okq, wait, out=1); w.link(blk, wait, out=0)
    w.link(wait, loop)

    # Ket qua: cac nhanh chay tu tren xuong (v1); nhanh "ket qua" o duoi cung vi co node Dung.
    kho_dashboard_sheets(w, loop, 2440, -700)

    cp = w.code("Chi phí lượt chạy", 2440, -160, js("chi_phi.js"))
    w.link(loop, cp, out=0)
    c3 = w.node("JSON chi phí", "n8n-nodes-base.convertToFile", 1.1, 2660, -160,
                {"operation": "toJson", "mode": "once", "options": {"format": True}})
    w.link(cp, c3)
    w3 = w.write_file("Lưu chi_phi.json", 2880, -160, "=" + OUT + "chi_phi_" + TS + ".json"); w.link(c3, w3)
    nk = w.code("Nhật ký request", 2440, 0, js("nhat_ky.js"))
    w.link(loop, nk, out=0)
    c2 = w.to_csv("CSV nhật ký", 2660, 0); w.link(nk, c2)
    w2 = w.write_file("Lưu nhat_ky.csv", 2880, 0, "=" + OUT + "nhat_ky_" + TS + ".csv"); w.link(c2, w2)
    bk = w.code("Bảng kết quả", 2440, 160, js("bang_ket_qua.js"))
    w.link(loop, bk, out=0)
    c1 = w.to_csv("CSV kết quả", 2660, 160); w.link(bk, c1)
    w1 = w.write_file("Lưu ket_qua.csv", 2880, 160, "=" + OUT + "ket_qua_" + TS + ".csv"); w.link(c1, w1)
    bc = w.node("Lượt này bị chặn?", "n8n-nodes-base.if", 2.2, 3100, 160,
                if_cond("c3", "={{ $('Chi phí lượt chạy').first().json.so_lieu.bi_chan }}", "gt", 0, typ="number"))
    w.link(w1, bc)
    stop = w.node("Dừng: gặp captcha / đăng nhập", "n8n-nodes-base.stopAndError", 1, 3320, 100, {
        "errorMessage": "Meta chặn (captcha / trang đăng nhập). Đã ngừng kiểm các ad còn lại theo quy định và đã ghi đủ kết quả, nhật ký, chi phí, kho và dashboard. Không chạy lại ngay; đợi vài giờ."})
    w.link(bc, stop, out=0)
    # Vong lap tu khoa o CUOI luong (sau khi kho, dashboard, chi phi, ket qua da ghi): form cho nguoi chon lam execution "dang cho" toi 24 gio.
    vong_lap_tu_khoa(w, None, 3320, 520, "Gộp vào kho")
    w.link(bc, "Chấm điểm từ khoá", out=1)

    w.note("## Meta Ads Intelligence – ad tiếng Khmer\n1. **SearchAPI** tìm ad MỚI theo từ khoá (country=KH, mới nhất trước)\n"
           "2. **Lọc ad tiếng Khmer**, bỏ ad **đã có trong kho**\n"
           "3. **Puppeteer** kiểm ID còn trên Ad Library + có phân phối ở Campuchia\n"
           "4. **DeepSeek** phân loại nhóm sản phẩm, công dụng, thông điệp\n"
           "5. Cập nhật **kho ad**, **dashboard HTML**, **Google Sheet**; ghi kết quả, nhật ký, chi phí",
           -40, -260, 700, 300, color=4)
    w.note("### Giới hạn đã được pháp chế duyệt\n- Tuần tự từng ad, **≥ 15 giây** giữa 2 request Ad Library\n"
           "- Tối đa **100 ID**/lượt (demo: 3)\n- Không đăng nhập, không vượt captcha\n"
           "- **Gặp captcha / trang đăng nhập → dừng**, các ad còn lại không gửi request\n- Ghi nhật ký mọi request",
           2180, 820, 560, 260, color=3)
    w.note("### Chưa đưa vào luồng tự động\nEngagement (like/share/view) chỉ lấy được ~22% ad (15/67 ở POC), "
           "số liệu là của bài viết, không phải ad → chạy riêng hằng tuần cho ad nổi bật.",
           3100, 860, 520, 180, color=6)
    w.note("### Google Sheet\nĐiền `google_sheet_id` trong node **Cấu hình** và tạo credential *Google Sheets OAuth2 API* "
           "rồi gắn vào 4 node `Sheets: …`. Để trống thì nhánh này tự bỏ qua.", 3980, -560, 420, 180, color=5)
    if form_key:
        dung_key_tu_form(w)
        w.dump(WF_CHAY_QUET, "Chạy quét (nhập API key, từ dashboard)", "chay_quet_nhap_key.json", khong_luu_du_lieu=True)
    else:
        w.dump("QoLqyIWCzfbxS9vb", "Demo – Meta Ads ad tiếng Khmer (mỹ phẩm, TPCN)", "demo_meta_ads_kh.json")


build_demo()
build_demo(form_key=True)


# =================== 2. WORKFLOW NAP DU LIEU POC ===================
w = WF()
t1 = w.node("Chạy tay", "n8n-nodes-base.manualTrigger", 1, 0, 300)
cfg_src = js("cau_hinh.js").replace("    bat_dau: new Date().toISOString(),",
                                    "    nguon_kho: 'poc_18_11',        // ad nap tu dot thu thap 18/11\n"
                                    "    so_ad_nap_toi_da: 400,\n    bat_dau: new Date().toISOString(),")
cfg = w.code("Cấu hình", 220, 300, cfg_src)
w.link(t1, cfg)
kho = doc_kho(w, 440, 300, cfg)
rc = w.node("Đọc CSV POC (18/11)", "n8n-nodes-base.readWriteFile", 1, 880, 300,
            {"operation": "read", "fileSelector": "/home/node/.n8n-files/evidence/B_searchapi/ads_B_searchapi.csv", "options": {}})
w.link(kho, rc)
ex = w.code("Tách CSV", 1100, 300, js("tach_csv.js"))
w.link(rc, ex)
cp = w.code("Chuẩn hoá ad POC", 1320, 300, js("chuan_hoa_poc.js"))
w.link(ex, cp)
kh = w.code("Lọc ad tiếng Khmer", 1540, 300, js("loc_khmer.js"))
w.link(cp, kh)
bo = w.code("Bỏ ad đã có trong kho", 1760, 300, js("bo_ad_da_co.js"))
w.link(kh, bo)
lim = w.code("Giới hạn số ad nạp", 1980, 300,
             "const n = Number($('Cấu hình').first().json.so_ad_nap_toi_da) || 400;\nreturn $input.all().slice(0, n);")
w.link(bo, lim)
tp, da = tao_prompt_ai(w, 2200, 300, batching=True)
w.link(lim, tp)
kho_dashboard_sheets(w, da, 2900, 300)
w.note("## Nạp dữ liệu POC (18/11) vào kho\nĐọc 692 ad SearchAPI đã lưu → lọc còn 375 ad tiếng Khmer → bỏ ad đã có trong kho → "
       "AI phân loại (5 ad/giây) → gộp vào kho, dựng dashboard, cập nhật Google Sheet.\n"
       "**Không tốn request SearchAPI, không chạy Puppeteer.** Chạy lại sẽ chỉ xử lý ad chưa có trong kho.",
       -40, -40, 760, 220, color=4)
w.dump("napDuLieuPoc001", "Nạp dữ liệu POC (375 ad tiếng Khmer) vào kho", "nap_du_lieu_poc.json")


# =================== 3. DUNG LAI DASHBOARD & GOOGLE SHEET TU KHO ===================
# Khong goi SearchAPI, khong AI, khong Puppeteer. Dung sau khi noi Google Sheet, hoac de lam moi dashboard.
w = WF()
t1 = w.node("Chạy tay", "n8n-nodes-base.manualTrigger", 1, 0, 300)
cfg = w.code("Cấu hình", 220, 300, js("cau_hinh.js"))
w.link(t1, cfg)
kho = doc_kho(w, 440, 300, cfg)
kho_dashboard_sheets(w, kho, 880, 300)
w.note("## Dựng lại dashboard & Google Sheet từ kho\nĐọc kho ad → tổng hợp → dashboard HTML + Google Sheet.\n"
       "**Không tốn SearchAPI, không gọi AI, không chạy Puppeteer.**", -40, 40, 640, 180, color=4)
w.dump("dungLaiDashboard1", "Dựng lại dashboard & Google Sheet từ kho", "dung_lai_dashboard.json")


# =================== 4. LAY TUONG TAC (HANG TUAN) ===================
# like / share / view cua BAI VIET goc tren Page (ScrapeCreators), khop noi dung voi ad -> ghi vao kho.
w = WF()
# NGUNG DUNG tu 26/11 (PO: crawl tuong tac qua lau). Giu lai de tham khao, da bo lich chay hang tuan.
t1 = w.node("Chạy tay", "n8n-nodes-base.manualTrigger", 1, 0, 300)
cfg = w.code("Cấu hình", 220, 380, js("cau_hinh.js"))
w.link(t1, cfg)
kho = doc_kho(w, 440, 380, cfg)
# Edge that tren may (cong debug 9222) -> dia chi WebSocket cho node Puppeteer. Khong mo -> Chromium trong Docker.
ed = w.node(TIM_EDGE, "n8n-nodes-base.httpRequest", 4.2, 880, 200, {
    "url": "={{ ($('Cấu hình').first().json.tuong_tac.edge_debug_url || 'http://0.0.0.0:1') + '/json/version' }}",
    "options": {"timeout": 3000}}, executeOnce=True, alwaysOutputData=True, onError="continueRegularOutput")
w.link(kho, ed)
cp = w.code("Chọn Page cần lấy tương tác", 880, 380, js("chon_page_tuong_tac.js"))
w.link(ed, cp)
lp = w.node("Lặp từng Page", "n8n-nodes-base.splitInBatches", 3, 1100, 380, {"options": {}})
w.link(cp, lp)
coP = w.node("Có Page?", "n8n-nodes-base.if", 2.2, 1320, 540,
             if_cond("p1", "={{ $json.khong_co_page }}", "true", typ="boolean", single=True))
w.link(lp, coP, out=1)
ts = w.code("Trạng thái Page", 1540, 640, "// Trang thai tai bai cua 1 Page (di qua moi vong tai trang)\nreturn $input.all();")
# Nguon bai: Puppeteer dang nhap tai khoan rieng (mac dinh) -> phien loi / checkpoint thi chuyen ScrapeCreators.
ng = w.node("Dùng Puppeteer đăng nhập?", "n8n-nodes-base.if", 2.2, 1540, 380,
            if_cond("p3", "={{ $('Cấu hình').first().json.tuong_tac.nguon_bai }}", "equals", "puppeteer"))
w.link(coP, ng, out=1)
pt = w.node("Puppeteer: tải bài Page (đăng nhập)", "CUSTOM.puppeteer", 1, 1760, 300, {
    "operation": "runCustomScript", "scriptCode": js("puppeteer_tuong_tac.js"),
    "options": {"headless": True, "browserWSEndpoint": WS_EDGE}},
    onError="continueRegularOutput")
w.link(ng, pt, out=0)
chp = w.node("Chờ 15 giây (Facebook)", "n8n-nodes-base.wait", 1.1, 1980, 300,
             {"amount": "={{ $json.pup_so_request ? 15 : 1 }}", "unit": "seconds"},
             webhookId="5b0c1f6e-7a3d-4b51-9b0a-tuongtac0wait")
w.link(pt, chp)
pl = w.node("Phiên lỗi? → ScrapeCreators", "n8n-nodes-base.if", 2.2, 2200, 300,
            if_cond("p4", "={{ $json.phien_loi }}", "true", typ="boolean", single=True))
w.link(chp, pl)
w.link(pl, ts, out=0)
w.link(ng, ts, out=1)
sc = w.node("ScrapeCreators: tải 1 trang bài", "n8n-nodes-base.httpRequest", 4.2, 1760, 640, {
    "url": "={{ 'https://api.scrapecreators.com/v1/facebook/profile/posts?url=' + encodeURIComponent('https://www.facebook.com/profile.php?id=' + $json.page_id) + ($json.cursor ? '&cursor=' + encodeURIComponent($json.cursor) : '') }}",
    "authentication": "genericCredentialType", "genericAuthType": "httpHeaderAuth",
    "options": {"timeout": 90000}}, credentials=CRED_SC, retryOnFail=True, maxTries=2, waitBetweenTries=3000,
    onError="continueRegularOutput")
w.link(ts, sc)
gb = w.code("Gom bài", 1980, 640, js("gom_bai.js"))
w.link(sc, gb)
tiep = w.node("Tải tiếp trang sau?", "n8n-nodes-base.if", 2.2, 2200, 640,
              if_cond("p2", "={{ $json.tiep }}", "true", typ="boolean", single=True))
w.link(gb, tiep)
w.link(tiep, ts, out=0)
kt = w.code("Khớp bài & đọc tương tác", 2420, 540, js("khop_tuong_tac.js"), alwaysOutputData=False)
w.link(tiep, kt, out=1)
w.link(coP, kt, out=0)
w.link(pl, kt, out=1)
w.link(kt, lp)
# Ket qua: (1) kho + dashboard + Sheets; (2) CSV chi tiet luot nay
kho_dashboard_sheets(w, lp, 1320, -560, gop_js="gop_tuong_tac_kho.js", gop_name="Gộp tương tác vào kho")
c1 = w.to_csv("CSV tương tác", 1320, 60); w.link(lp, c1, out=0)
w1 = w.write_file("Lưu tuong_tac.csv", 1540, 60, "=" + OUT + "tuong_tac_" + TS + ".csv"); w.link(c1, w1)
w.note("## Lấy tương tác (hằng tuần)\nChọn ad mỹ phẩm / TPCN chưa có số (≤ 180 ngày) → tải bài gần nhất của Page → khớp nội dung → "
       "đọc like / share của **bài viết** → ghi vào kho, dashboard, Google Sheet.\n"
       "**Nguồn bài:** Puppeteer đăng nhập tài khoản riêng (pháp chế duyệt 26/11, không tốn credit; tối đa 10 Page, "
       "25 lần cuộn/Page, cách ≥ 15 giây; gặp checkpoint → dừng, chuyển ScrapeCreators). "
       "Đổi `nguon_bai: 'scrapecreators'` trong Cấu hình để chỉ dùng API (trần 100 credit/lượt).",
       -40, -40, 860, 260, color=4)
w.note("### Đọc số đúng cách\nSố là của **bài viết gốc trên Page** (gồm tương tác tự nhiên), không phải riêng quảng cáo. "
       "Không khớp = ad không đăng lên Page (nghi dark post); Page riêng tư = không đọc được.", 1520, 820, 520, 180, color=6)
w.note("## ⛔ NGỪNG DÙNG từ 26/11\nCrawl tương tác quá lâu (~7 phút/Page) nên không chạy nữa; dashboard và Google Sheet "
       "không còn phần tương tác. Workflow giữ lại để tham khảo, đã bỏ lịch chạy.", -40, -360, 860, 150, color=3)
w.dump("layTuongTac0001", "[NGỪNG] Lấy tương tác (crawl quá lâu, không dùng từ 26/11)", "lay_tuong_tac.json")


# =================== 4b. VONG LAP TU KHOA (human-in-the-loop) ===================
w = WF()
t1 = w.node("Chạy tay", "n8n-nodes-base.manualTrigger", 1, 0, 300)
dtk = doc_tu_khoa(w, 220, 380)
w.link(t1, dtk)
cfg = w.code("Cấu hình", 440, 380, js("cau_hinh.js"))
w.link(dtk, cfg)
kho = doc_kho(w, 660, 380, cfg)
vong_lap_tu_khoa(w, kho, 1100, 380, "Kho hiện tại")
w.note("## Vòng lặp từ khoá (người chọn)\nWorkflow quét ad đã có sẵn bước này ở cuối; workflow này để chạy tay (ví dụ sau khi sửa kho).\n"
       "1. Chấm điểm từ khoá từ kho (50% tỷ lệ ad phù hợp, 30% số ad phù hợp, 20% ad mới 60 ngày) → đề xuất tối đa 30 từ\n"
       "2. **Máy ghi sẵn top 20** vào `tu_khoa/keyword_chon.json` → lượt quét sau đọc file này\n"
       "3. Người chọn ở form tick: " + FORM_TU_KHOA_URL + "\n"
       "Từ đang dùng mà kho còn < 5 ad được giữ lại để đo tiếp. Tên sản phẩm chỉ gợi ý, không tự chọn (tốn SearchAPI).",
       -40, -40, 980, 260, color=4)
w.dump(WF_TOI_UU_TU_KHOA, "Tối ưu từ khoá (vòng lặp, người chọn)", "toi_uu_tu_khoa.json")


# =================== 4c. FORM CHON TU KHOA (tick o, link co dinh) ===================
w = WF()
ft = w.node("Mở form chọn từ khoá", "n8n-nodes-base.formTrigger", 2.2, 0, 300, {
    "formTitle": "Chọn từ khoá cho lượt quét sau",
    "formDescription": "Bấm Tiếp tục để xem đề xuất mới nhất của máy và tick chọn từ khoá.",
    "formFields": {"values": [{"fieldLabel": "Người chọn", "placeholder": "tên của bạn (tuỳ chọn)", "requiredField": False}]},
    "responseMode": "onReceived", "options": {"path": FORM_TU_KHOA_PATH, "buttonLabel": "Tiếp tục"},
    **({"authentication": "basicAuth"} if FORM_AUTH else {})},
    webhookId="b1f2c3d4-5e6f-4a7b-8c9d-chontukhoa01")
r1 = w.node("Đọc đề xuất mới nhất", "n8n-nodes-base.readWriteFile", 1, 220, 200,
            {"operation": "read", "fileSelector": TU_KHOA_DIR + "de_xuat_moi_nhat.json", "options": {}},
            alwaysOutputData=True, onError="continueRegularOutput")
r2 = w.node("Đọc lựa chọn hiện tại", "n8n-nodes-base.readWriteFile", 1, 440, 200,
            {"operation": "read", "fileSelector": TU_KHOA_FILE, "options": {}},
            alwaysOutputData=True, onError="continueRegularOutput")
DOC_JSON_BIN = ("let d = {};\ntry {\n  const it = $input.first();\n  if (it && it.binary && it.binary.data) {\n"
                "    const x = JSON.parse((await this.helpers.getBinaryDataBuffer(0, 'data')).toString('utf8'));\n"
                "    d = Array.isArray(x) ? x[0] : x;\n  }\n} catch (e) { d = {}; }\nreturn [{ json: d }];")
pj = w.code("Đề xuất (JSON)", 330, 380, DOC_JSON_BIN)
pc =w.code("Lựa chọn hiện tại (JSON)", 550, 380, DOC_JSON_BIN)
r3 = w.node("Đọc từ điển dịch", "n8n-nodes-base.readWriteFile", 1, 660, 200,
            {"operation": "read", "fileSelector": TU_KHOA_DIR + "dich_tu_khoa.json", "options": {}},
            alwaysOutputData=True, onError="continueRegularOutput")
cdich = w.code("Cần dịch?", 770, 380, js("tu_khoa_can_dich.js"))
w.link(ft, r1); w.link(r1, pj); w.link(pj, r2); w.link(r2, pc); w.link(pc, r3); w.link(r3, cdich)
co = w.node("Có từ Khmer chưa dịch?", "n8n-nodes-base.if", 2.2, 880, 200,
            if_cond("d1", "={{ $json.so_can_dich }}", "gt", 0, typ="number"))
w.link(cdich, co)
aid = w.node("DeepSeek: dịch từ khoá", "n8n-nodes-base.httpRequest", 4.2, 1000, 60, {
    "method": "POST", "url": "https://api.vilao.ai/v1/chat/completions",
    "authentication": "genericCredentialType", "genericAuthType": "httpBearerAuth",
    "sendBody": True, "specifyBody": "json", "jsonBody": "={{ JSON.stringify($json.ai_body) }}",
    "options": {"timeout": 60000}}, credentials=CRED_AI, retryOnFail=True, maxTries=2, waitBetweenTries=3000,
    onError="continueRegularOutput")
w.link(co, aid, out=0)
gd = w.code("Gộp bản dịch", 1120, 60, js("tu_khoa_gop_dich.js"))
w.link(aid, gd)
td = w.code("Từ điển ra file", 1240, -60, "return [{ json: $input.first().json.file_tu_dien }];")
jd = w.node("JSON từ điển", "n8n-nodes-base.convertToFile", 1.1, 1460, -60,
            {"operation": "toJson", "mode": "once", "options": {"format": True}})
fd = w.write_file("Lưu dich_tu_khoa.json", 1680, -60, TU_KHOA_DIR + "dich_tu_khoa.json")
w.link(gd, td); w.link(td, jd); w.link(jd, fd)
dn = w.code("Dựng ô chọn", 1240, 200, js("tu_khoa_form_dung.js"))
w.link(gd, dn); w.link(co, dn, out=1)
pg = w.node("Trang tick chọn", "n8n-nodes-base.form", 2.3, 1460, 200, {
    "operation": "page", "formTitle": "={{ $json.tieu_de }}", "formDescription": "={{ $json.mo_ta }}",
    "defineForm": "json", "jsonOutput": "={{ JSON.stringify($json.fields) }}",
    "options": {"buttonLabel": "Lưu lựa chọn"}}, webhookId="b1f2c3d4-5e6f-4a7b-8c9d-chontukhoa02")
w.link(dn, pg)
ad = w.code("Áp dụng lựa chọn", 1680, 200, js("tu_khoa_ap_dung.js"))
w.link(pg, ad)
j3 = w.node("JSON lựa chọn", "n8n-nodes-base.convertToFile", 1.1, 1900, 200, {"operation": "toJson", "mode": "once", "options": {"format": True}})
f3 = w.write_file("Ghi keyword_chon.json (người chọn)", 2120, 120, TU_KHOA_FILE)
f4 = w.write_file("Lưu lựa chọn theo lượt", 2120, 280,
                  "=" + TU_KHOA_DIR + "chon_{{ $('Áp dụng lựa chọn').first().json.luc.replace(/[-:]/g, '').slice(0, 15) }}.json")
w.link(ad, j3); w.link(j3, f3); w.link(j3, f4)
xong = w.node("Đã lưu", "n8n-nodes-base.form", 2.3, 2340, 200, {
    "operation": "completion", "respondWith": "text", "completionTitle": "Đã lưu lựa chọn",
    "completionMessage": "={{ 'Lượt quét sau dùng ' + $('Áp dụng lựa chọn').first().json.so_tu_khoa + ' từ khoá: ' + $('Áp dụng lựa chọn').first().json.tu_khoa.join(', ') }}",
    "options": {}}, webhookId="b1f2c3d4-5e6f-4a7b-8c9d-chontukhoa03")
w.link(f4, xong)   # f3 (tren) chay truoc, roi f4 -> trang hoan tat (trang hoan tat lam execution dung cho)
w.note("## Form chọn từ khoá\nLink cố định: **" + FORM_TU_KHOA_URL + "** (workflow phải đang bật).\n"
       "Hiện đề xuất mới nhất (sau lượt quét gần nhất) dạng ô tick; ô đã tick sẵn = danh sách đang dùng. "
       "Bấm Lưu → ghi `tu_khoa/keyword_chon.json`, lượt quét sau dùng ngay. Không mở form → giữ top 20 của máy.",
       -40, -40, 900, 180, color=4)
w.dump(WF_FORM_TU_KHOA, "Form chọn từ khoá (tick chọn)", "form_chon_tu_khoa.json")


# =================== 5. PHAN TICH SAU BANG AI (bo sung truong insight cho ad da co trong kho) ===================
def phan_tich_wf(wid, ten, fname, so_ad=None):
    w = WF()
    t1 = w.node("Chạy tay", "n8n-nodes-base.manualTrigger", 1, 0, 300)
    src = js("cau_hinh.js")
    if so_ad:
        src = src.replace("phan_tich: { so_ad_toi_da: 300,", "phan_tich: { so_ad_toi_da: %d," % so_ad)
        assert "so_ad_toi_da: %d," % so_ad in src
    cfg = w.code("Cấu hình", 220, 300, src)
    w.link(t1, cfg)
    kho = doc_kho(w, 440, 300, cfg)
    tp = w.code("Tạo prompt bổ sung", 880, 300, js("tao_prompt_bo_sung.js"))
    w.link(kho, tp)
    co = w.node("Có ad cần phân tích?", "n8n-nodes-base.if", 2.2, 1100, 300,
                if_cond("b1", "={{ $json.khong_co_ad }}", "true", typ="boolean", single=True))
    w.link(tp, co)
    ai = w.node("DeepSeek: phân tích sâu", "n8n-nodes-base.httpRequest", 4.2, 1320, 380, {
        "method": "POST", "url": "={{ $('Cấu hình').first().json.ai_base_url }}/chat/completions",
        "authentication": "genericCredentialType", "genericAuthType": "httpBearerAuth",
        "sendBody": True, "specifyBody": "json", "jsonBody": "={{ JSON.stringify($json.ai_body) }}",
        "options": {"timeout": 120000, "batching": {"batch": {"batchSize": 5, "batchInterval": 1000}}}},
        credentials=CRED_AI, retryOnFail=True, maxTries=3, waitBetweenTries=5000, onError="continueRegularOutput")
    w.link(co, ai, out=1)
    da = w.code("Đọc kết quả bổ sung", 1540, 380, js("doc_bo_sung.js"))
    w.link(ai, da)
    kho_dashboard_sheets(w, da, 1760, 380, gop_js="gop_bo_sung_kho.js", gop_name="Gộp phân tích vào kho")
    w.note("## Phân tích sâu bằng AI\nAI đọc lại caption các ad mỹ phẩm / TPCN **đã có trong kho** để lấy: subcategory (cây Ngành → Category → "
           "Subcategory), nhu cầu, đối tượng, pain point, tên sản phẩm, thương hiệu, USP, angle, hook, giá, ưu đãi → ghi vào kho, "
           "dựng lại 8 dashboard.\nChỉ xử lý ad **chưa có** subcategory (đổi `phan_tich.lam_lai_tat_ca` để làm lại). "
           "Không đổi phân loại ngành / relevance cũ. Không tốn SearchAPI, không chạy Puppeteer.", -40, -40, 860, 220, color=4)
    w.dump(wid, ten, fname)


phan_tich_wf("phanTichSau0001", "Phân tích sâu bằng AI (subcategory, nhu cầu, USP, hook, giá)", "phan_tich_sau.json")
phan_tich_wf("testPhanTich10", "TEST – Phân tích sâu 10 ad", "test_phan_tich_10.json", so_ad=10)
