// Gioi han so ID dua qua Puppeteer + AI (tran cung 100 da duyet).
// Khong co ad moi -> 1 item danh dau, de vong lap van chay qua va kho / dashboard / Google Sheet van cap nhat.
const cfg = $('Cấu hình').first().json;
const max = Math.min(Number(cfg.so_id_kiem_toi_da) || 0, Number(cfg.gioi_han_cung_id) || 100, 100);
// Chia deu theo tu khoa (xoay vong), de tu khoa nao cung co ad duoc kiem -> vong lap cham diem tu khoa co du lieu.
const nhom = new Map();
for (const i of $input.all().filter((x) => x.json.ad_library_id)) {
  const k = String(i.json.tu_khoa || '').split(' | ')[0];
  if (!nhom.has(k)) nhom.set(k, []);
  nhom.get(k).push(i);
}
const items = [];
for (let vong = 0; items.length < max; vong++) {
  let them = 0;
  for (const L of nhom.values()) { if (L[vong] && items.length < max) { items.push(L[vong]); them++; } }
  if (!them) break;
}
return items.length ? items : [{ json: { khong_co_ad_moi: true } }];
