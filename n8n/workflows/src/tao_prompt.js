// Tao request cho DeepSeek (prompt giong het scripts/test_C_ai_filter.py + truong insight).
// Caption KHONG cat (truoc day cat 1.200 ky tu); chuan hoa NFC va bo ky tu zero-width.
const cfg = $('Cấu hình').first().json;
const SYSTEM = __SYSTEM_PROMPT__;
const sach = (t) => String(t || '').normalize('NFC').replace(/[​-‍⁠﻿­]/g, '');
return $input.all().map((item) => {
  const a = item.json;
  let dom = '';
  try { dom = a.link_url && a.link_url !== 'N/A' ? new URL(a.link_url).host : ''; } catch (e) { dom = ''; }
  const cap = sach(a.body_text);
  const user = JSON.stringify({ page_name: a.page_name, caption: cap,
    cta: a.cta_text, landing_domain: dom || 'N/A', media_type: a.media_type });
  return { json: { ...a, caption_sach: cap, ai_body: {
    model: cfg.ai_model, temperature: 0, stream: false,
    max_tokens: cfg.ai_tat_thinking ? 3000 : 6000,   // co angle_bang_chung (trich dan) nen can nhieu token hon
    response_format: { type: 'json_object' },
    messages: [{ role: 'system', content: SYSTEM }, { role: 'user', content: user }],
    ...(cfg.ai_tat_thinking ? { thinking: { type: 'disabled' } } : {}),   // chi API chinh thuc
  } } };
});
