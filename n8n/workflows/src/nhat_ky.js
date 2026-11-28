// Nhat ky moi request toi Ad Library (yeu cau cua phap che: ghi log moi request).
const rows = [];
for (const i of $input.all()) for (const l of i.json.nhat_ky_request || []) rows.push({ json: l });
return rows.length ? rows : [{ json: { ghi_chu: 'khong co request nao' } }];
