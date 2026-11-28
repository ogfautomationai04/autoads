// Cot CSV POC (evidence/B_searchapi/ads_B_searchapi.csv) -> ten truong dung chung. Bo BOM o ten cot dau.
return $input.all().map((it) => {
  const j = Object.fromEntries(Object.entries(it.json).map(([k, v]) => [k.replace(/^﻿/, ''), v]));
  return { json: { ...j,
    tu_khoa: j.keyword, thu_thap_luc: String(j.collected_at || '').slice(0, 10),
    start_date: String(j.start_date || '').slice(0, 10), end_date: String(j.end_date || '').slice(0, 10),
    is_active: String(j.is_active).toLowerCase(), verify_status: 'chua_kiem', o_cam: 'chua_kiem' } };
});
