// Doc kho ad (n8n/output/kho/ads_master.json). Chua co file -> kho rong.
let ads = [];
try {
  const it = $input.first();
  if (it && it.binary && it.binary.data) {
    const buf = await this.helpers.getBinaryDataBuffer(0, 'data');
    const d = JSON.parse(buf.toString('utf8'));
    const o = Array.isArray(d) && d.length && d[0] && Array.isArray(d[0].ads) ? d[0] : d;
    ads = Array.isArray(o) ? o : (o.ads || []);
  }
} catch (e) { ads = []; }
return [{ json: { ads, so_ad_trong_kho: ads.length } }];
