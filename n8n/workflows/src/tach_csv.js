// Tach file CSV (co BOM, co xuong dong trong o) -> 1 item / dong.
const buf = await this.helpers.getBinaryDataBuffer(0, 'data');
const text = buf.toString('utf8').replace(/^﻿/, '');
const rows = []; let row = [], f = '', q = false;
for (let i = 0; i < text.length; i++) {
  const c = text[i];
  if (q) { if (c === '"') { if (text[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
  else if (c === '"') q = true;
  else if (c === ',') { row.push(f); f = ''; }
  else if (c === '\n') { row.push(f.replace(/\r$/, '')); rows.push(row); row = []; f = ''; }
  else f += c;
}
if (f || row.length) { row.push(f); rows.push(row); }
const [h, ...rest] = rows;
return rest.filter((r) => r.length > 1).map((r) => ({ json: Object.fromEntries(h.map((k, i) => [k, r[i] ?? ''])) }));
