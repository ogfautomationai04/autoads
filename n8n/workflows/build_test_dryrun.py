# -*- coding: utf-8 -*-
"""Ban CHAY THU KHONG TON TIEN cua workflow demo: thay SearchAPI bang du lieu da luu (18/11)
va thay DeepSeek bang ket qua gia lap. Puppeteer van chay that. Dung de kiem day noi node truoc khi tieu tien.
Chay sau build_workflow.py:  python n8n/workflows/build_test_dryrun.py
"""
import json, glob, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
want = {'collagen': None, 'សម្រស់': None}
for f in sorted(glob.glob(os.path.join(ROOT, 'evidence', 'B_searchapi', 'raw', '*_p1.json'))):
    q = json.load(open(f, encoding='utf-8')).get('search_parameters', {}).get('q')
    if q in want:
        want[q] = f
wf = json.load(open(os.path.join(HERE, 'demo_meta_ads_kh.json'), encoding='utf-8'))
by = {n['name']: n for n in wf['nodes']}
items = []
for kw, f in want.items():
    slim = []
    for a in json.load(open(f, encoding='utf-8'))['ads']:
        s = a.get('snapshot') or {}
        snap = {k: s.get(k) for k in ['body', 'cards', 'images', 'videos', 'cta_type', 'cta_text', 'link_url'] if k in s}
        snap['cards'] = [{k: c.get(k) for k in ('body', 'link_url', 'original_image_url')} for c in snap.get('cards') or []]
        slim.append({k: a.get(k) for k in ['ad_archive_id', 'page_id', 'page_name', 'start_date', 'end_date',
                                           'is_active', 'publisher_platform']} | {'snapshot': snap})
    items.append({'json': {'search_parameters': {'q': kw}, 'ads': slim}})


def to_code(node, src):
    node.update({'type': 'n8n-nodes-base.code', 'typeVersion': 2, 'parameters': {'jsCode': src}})
    for k in ('retryOnFail', 'maxTries', 'waitBetweenTries'):
        node.pop(k, None)


to_code(by['SearchAPI: tìm ad'], '// THU KHONG TON TIEN: du lieu SearchAPI da luu ngay 18/11\nreturn '
        + json.dumps(items, ensure_ascii=False) + ';')
to_code(by['DeepSeek: phân loại'], "// GIA LAP AI (khong goi DeepSeek)\nreturn $input.all().map(() => ({ json: { choices: [{ message: { content: JSON.stringify({relevance:'relevant',category:'my_pham',product_group:'skincare',is_b2b:false,language:'km',content_label:'khac',text_quality:'ok',confidence:0.5,reason:'GIA LAP',cong_dung:['duong_am'],thong_diep_chinh:'GIA LAP',co_khuyen_mai:false,sub_category:'tpcn/dep_tu_trong/collagen',nhu_cau:['duong_am_phuc_hoi','sai_ma'],doi_tuong:['phu_nu_tre'],pain_point:'GIA LAP',ten_san_pham:'GIA LAP',thuong_hieu:'GIA LAP',usp:'GIA LAP',loai_usp:['thanh_phan_hoat_chat'],angle:'thanh_phan',hook:'GIA LAP',loai_hook:'cau_hoi',gia:'$12.5',gia_goc:null,tien_te:'usd',uu_dai:['freeship']}) } }], usage: { prompt_tokens: 1100, completion_tokens: 80 } } }));")
by['Cấu hình']['parameters']['jsCode'] = by['Cấu hình']['parameters']['jsCode'].replace('so_id_kiem_toi_da: 3,', 'so_id_kiem_toi_da: 2,')
# Ban thu dung kho / dashboard / thu muc ket qua RIENG -> khong lan du lieu gia lap vao kho that.
_s = json.dumps(wf, ensure_ascii=False)
for a, b in [('/home/node/.n8n-files/kho/', '/home/node/.n8n-files/demo/thu_nghiem/kho/'),
             ('/home/node/.n8n-files/dashboard/', '/home/node/.n8n-files/demo/thu_nghiem/dashboard/'),
             ('/home/node/.n8n-files/demo/ket_qua_', '/home/node/.n8n-files/demo/thu_nghiem/ket_qua_'),
             ('/home/node/.n8n-files/demo/nhat_ky_', '/home/node/.n8n-files/demo/thu_nghiem/nhat_ky_'),
             ('/home/node/.n8n-files/demo/chi_phi_', '/home/node/.n8n-files/demo/thu_nghiem/chi_phi_')]:
    _s = _s.replace(a, b)
wf = json.loads(_s); by = {n['name']: n for n in wf['nodes']}
wf['name'] = 'TEST – toàn luồng (dữ liệu đã lưu, AI giả lập)'
wf['id'] = 'testDryRun0001'
json.dump(wf, open(os.path.join(HERE, 'test_dryrun.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('OK test_dryrun.json', [len(i['json']['ads']) for i in items])

# Bien the: gia lap Meta chan o ad thu 2 (khong gui request), 3 ID.
import copy
w2 = json.loads(json.dumps(wf, ensure_ascii=False).replace('/thu_nghiem/kho/', '/thu_nghiem/kho_chan/'))
b2 = {n['name']: n for n in w2['nodes']}
b2['Cấu hình']['parameters']['jsCode'] = b2['Cấu hình']['parameters']['jsCode'].replace('so_id_kiem_toi_da: 2,', 'so_id_kiem_toi_da: 3,')
pp = b2['Puppeteer: kiểm ID & Campuchia']['parameters']
pp['scriptCode'] = pp['scriptCode'].replace("const out = { ...$json,", "if ($runIndex === 1) { log.push({ ad_library_id: id, buoc: 'B1_ton_tai', url: 'GIA LAP', thoi_diem: new Date().toISOString(), ms: 0, ket_qua: 'bi_chan:captcha (GIA LAP)' }); return [{ ...$json, verify_status: 'blocked', blocked: true, o_cam: 'chua_kiem', ghi_chu_kiem: 'captcha (GIA LAP)', nhat_ky_request: log, kiem_luc: new Date().toISOString() }]; }\nconst out = { ...$json,", 1)
w2['name'] = 'TEST – giả lập bị Meta chặn ở ad thứ 2'; w2['id'] = 'testDryRunChan1'
json.dump(w2, open(os.path.join(HERE, 'test_dryrun_chan.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('OK test_dryrun_chan.json')
