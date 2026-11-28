// Gop ban dich AI vao tu dien (chi nhan tu da hoi), ghi lai file tu dien.
const truoc = $('Cần dịch?').first().json;
const d = $input.first().json || {};
let moi = {};
try {
  const t = String((((d.choices || [])[0] || {}).message || {}).content || '');
  const o = JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1));
  for (const k of truoc.can_dich) if (typeof o[k] === 'string' && o[k].trim()) moi[k] = o[k].trim().slice(0, 60);
} catch (e) { moi = {}; }
// file tu dien chi luu phan AI dich (tu co san nam trong code)
let fileCu = {};
for (const [k, v] of Object.entries(truoc.dich)) fileCu[k] = v;
return [{ json: { dich: { ...truoc.dich, ...moi }, file_tu_dien: { ...fileCu, ...moi }, moi_dich: Object.keys(moi).length } }];
