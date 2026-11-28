// Bo ad DA CO trong kho (da kiem + da phan loai o luot truoc) -> chi ad MOI di qua Puppeteer + AI.
// Ad cu van duoc ghi nhan "lan cuoi thay" o buoc Gop vao kho. Thay cho node loc trung cua n8n
// (node do danh dau "da thay" TRUOC khi xu ly -> mat ad khi bi chan hoac vuot tran 100).
const kho = new Set(($('Kho hiện tại').first().json.ads || []).map((a) => String(a.ad_library_id)));
const moi = $input.all().filter((i) => i.json.ad_library_id && !kho.has(String(i.json.ad_library_id)));
return moi;
