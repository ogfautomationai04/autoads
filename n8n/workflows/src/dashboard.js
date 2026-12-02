// Dung trang dashboard HTML tu chua (khong can internet). Toan bo 8 dashboard + drill-down 360° chay trong trinh duyet:
// src/dashboard_app.js (chen luc build) doc du lieu tung ad (du_lieu_360) va tinh lai moi thu theo pham vi dang chon.
const T = $input.first().json;
const APP = __DASHBOARD_APP__;
const vn = (d) => (d && /^\d{4}-\d{2}-\d{2}/.test(d) ? d.slice(8, 10) + '/' + d.slice(5, 7) + '/' + d.slice(0, 4) : '—');
const json = (o) => JSON.stringify(o).replace(/</g, '\\u003c');   // an toan khi nam trong <script>
const C = T.cfg360 || {};
const D = T.du_lieu_360 || [];

const html = `<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<script>try{var t=localStorage.getItem("giao_dien");if(t==="light"||t==="dark")document.documentElement.setAttribute("data-theme",t)}catch(e){}</script><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Meta Ads Campuchia 360°</title>
<style>
/* Dark-first: mac dinh giao dien toi cho moi nguoi xem; giao dien sang khi bam nut (hoac nguoi xem chon sang ro rang) */
:root{color-scheme:dark;--bg:#121211;--card:#1a1a19;--fg:#f0efec;--fg2:#c3c2b7;--muted:#9a998f;--line:#2e2d2a;--accent:#3987e5;--track:#22303f;--up:#5cc28a;--down:#ee8a85}
:root[data-theme="light"]{color-scheme:light;--bg:#f4f5f3;--card:#fcfcfb;--fg:#0b0b0b;--fg2:#52514e;--muted:#6e6d68;--line:#e2e1dc;--accent:#2a78d6;--track:#e6edf7;--up:#0f6e3f;--down:#a3332f}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans Khmer","Khmer OS",sans-serif}
header{padding:20px 20px 12px;border-bottom:1px solid var(--line);background:var(--card);display:flex;justify-content:space-between;align-items:flex-start;gap:16px}
.theme{flex:none;border:1px solid var(--line);border-radius:999px;padding:5px 12px;font-size:13px;color:var(--fg2);background:var(--bg)}.theme:hover{border-color:var(--accent);color:var(--fg)}a.theme{text-decoration:none;cursor:pointer}.hd-act{display:flex;gap:8px;flex:none;flex-wrap:wrap;justify-content:flex-end}h1{font-size:21px;margin:0 0 4px;letter-spacing:-.01em}.sub{color:var(--muted);font-size:13px}
.muted{color:var(--muted)}.cov{font-size:12px;color:var(--muted);margin:8px 0 4px}.cov code{font-size:11px}
button{font:inherit;color:inherit;background:none;border:0;padding:0;cursor:pointer;text-align:left}
.lk{color:var(--accent);font-weight:600}.lk:hover{text-decoration:underline}
#app{display:grid;grid-template-columns:270px minmax(0,1fr);min-height:80vh}
.side{background:var(--card);border-right:1px solid var(--line);padding:14px 16px;position:sticky;top:env(safe-area-inset-top,0px);align-self:start;max-height:100vh;overflow:auto;font-size:13px}
.side-h{font-size:11px;letter-spacing:.06em;color:var(--muted);margin:2px 0 8px 6px}.side-note{font-size:12px;color:var(--muted);margin:12px 6px 0}
.tr{display:flex;align-items:center;gap:4px;padding:3px 4px;border-radius:6px}.tr.on,.root.on{background:color-mix(in srgb,var(--accent) 15%,transparent)}
.tg{width:18px;color:var(--muted)}.dot{width:18px;text-align:center;color:var(--muted)}.tn{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.tn:hover{color:var(--accent)}
.root{display:flex;width:100%;padding:4px 6px;border-radius:6px;margin-bottom:4px;font-weight:600}.tc{font-size:11px;color:var(--muted);margin-left:auto;padding-left:6px}
.main{padding:14px 20px 48px;min-width:0}
.stick{position:sticky;top:env(safe-area-inset-top,0px);z-index:5;margin:-14px -20px 8px;padding:0 20px;background:color-mix(in srgb,var(--bg) 94%,transparent);backdrop-filter:blur(6px);border-bottom:1px solid var(--line)}
.tabs{display:flex;gap:6px;overflow-x:auto;padding:8px 0 6px;scrollbar-width:thin}
.tab{white-space:nowrap;padding:6px 10px;border-radius:999px;color:var(--fg2);font-size:13px;border:1px solid var(--line);background:var(--card)}.tab b{color:var(--accent);margin-right:4px;font-weight:600}
.tab:hover{border-color:var(--accent)}.tab.on{background:var(--accent);border-color:var(--accent);color:#fff}.tab.on b{color:#fff}
.crumbs{display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:2px 0 8px}.crumb{border:1px solid var(--line);border-radius:999px;padding:3px 10px;font-size:12px;background:var(--card)}.crumb:hover{border-color:var(--accent)}
.crumb.here{border-color:var(--accent);font-weight:600}.crumb.up{background:var(--accent);border-color:var(--accent);color:#fff;font-weight:600}
.filters{margin-bottom:6px;font-size:13px}.filters summary{cursor:pointer;color:var(--fg2)}
.frow,.ctl{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;margin:8px 0;font-size:12px;color:var(--fg2)}.frow label,.ctl label{display:flex;gap:5px;align-items:center}
select,input{font:inherit;color:var(--fg);background:var(--card);border:1px solid var(--line);border-radius:6px;padding:3px 6px;max-width:180px}.q input{width:200px}
.btn{border:1px solid var(--line);border-radius:6px;padding:3px 10px;font-size:12px;background:var(--card)}.pri{background:var(--accent);color:#fff;border-color:var(--accent)}
.sec-h{display:flex;gap:14px;align-items:flex-start;margin:14px 0}.sec-n{font:600 13px/1 ui-monospace,monospace;color:var(--accent);border:1px solid var(--accent);border-radius:6px;padding:6px 7px;margin-top:3px}
h2{font-size:19px;margin:0}.scope{color:var(--muted);font-weight:500}.q{margin:2px 0 0;color:var(--muted)}h3{font-size:14px;margin:0 0 12px}
.kpis{display:grid;grid-template-columns:repeat(6,1fr);gap:12px;margin-bottom:16px}
.kpi,.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px}.kpi{position:relative}
.kpi-hit{position:absolute;inset:0;border-radius:12px}.kpi-hit:hover{outline:2px solid var(--accent)}
.kpi .v{font-size:26px;font-weight:650;margin:2px 0;font-variant-numeric:tabular-nums}.kpi .l,.kpi .n{font-size:12px;color:var(--muted)}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:16px;margin-bottom:16px}.card{margin-bottom:16px}.grid2>.card{margin-bottom:0}
.ins{margin:0;padding-left:18px}.ins li{margin-bottom:6px}
.bars{display:flex;flex-direction:column;gap:5px;margin-bottom:10px}.bar-row{display:grid;grid-template-columns:minmax(120px,200px) 1fr 110px;gap:10px;align-items:center}
.bar-label{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.bar-track{background:var(--track);border-radius:4px;height:12px}.bar{background:var(--accent);height:12px;border-radius:4px}
.bar-val{font-variant-numeric:tabular-nums;font-size:13px}.xbar{display:inline-block;width:44px;height:6px;background:var(--track);border-radius:3px;margin-left:6px;vertical-align:middle}.xbar i{display:block;height:6px;background:var(--accent);border-radius:3px}
.tbl-wrap{overflow:auto;max-height:620px}table{border-collapse:collapse;width:100%;font-size:13px}
th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}th{color:var(--muted);font-weight:600;font-size:12px;position:sticky;top:0;background:var(--card);z-index:1}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
tbody tr:hover td{background:color-mix(in srgb,var(--accent) 5%,transparent)}
.heat{background:color-mix(in srgb,var(--accent) calc(var(--a)*100%),transparent)}table.mx td,table.mx th{text-align:center}table.mx td:first-child,table.mx th:first-child{text-align:left}
.mini{display:inline-flex;gap:2px;align-items:flex-end;height:18px}.mini i{display:block;width:7px;background:var(--accent);border-radius:2px 2px 0 0}
.sig{white-space:nowrap;font-weight:600}.sig.su{color:var(--up)}.sig.sd{color:var(--down)}.sig.sn{color:var(--muted);font-weight:400}
.badge{display:inline-block;padding:1px 8px;border-radius:999px;font-size:12px;border:1px solid var(--line);white-space:nowrap}
.badge.b3{background:var(--accent);color:#fff;border-color:var(--accent)}.badge.b2{background:color-mix(in srgb,var(--accent) 22%,transparent);border-color:transparent}.badge.b1{color:var(--fg2)}
.hero{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:12px}.hero-v{font-size:40px;font-weight:700;line-height:1}.hero-v span{font-size:18px;color:var(--muted);font-weight:500}.hero-n{font-weight:600;margin:6px 0 2px}
.ring{width:84px;height:84px;flex:none}.ring-bg{fill:none;stroke:var(--track);stroke-width:8}.ring-fg{fill:none;stroke:var(--accent);stroke-width:8;stroke-linecap:round}.ring text{fill:var(--fg);font:700 20px system-ui}
.crit{margin-bottom:10px}.crit-h{display:flex;justify-content:space-between;font-size:13px;margin-bottom:4px;gap:8px}
details summary{cursor:pointer}details ul{margin:6px 0 0;padding-left:18px}
.kw-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:16px}.kw .kw-h{display:flex;justify-content:space-between;gap:10px;margin-bottom:12px}.kw h3{margin:2px 0}
.kw-row{display:grid;grid-template-columns:150px 1fr;gap:10px;font-size:13px}.kw-l{font-weight:600}.kw-l span{display:block;font-weight:400;color:var(--muted);font-size:12px}
.plus{color:var(--muted);font-size:12px;margin:4px 0 4px 4px}.hyp{border-top:1px solid var(--line);margin-top:12px;padding-top:10px}.hyp b{color:var(--accent)}.hyp p{margin:6px 0 0}
.prof{display:grid;grid-template-columns:1fr;gap:0}.pi{display:grid;grid-template-columns:160px 1fr;gap:10px;padding:7px 0;border-bottom:1px solid var(--line);font-size:13px}
.detail{display:flex;flex-wrap:wrap;gap:8px;align-items:center;background:color-mix(in srgb,var(--accent) 9%,transparent);padding:8px 12px;border-radius:8px;margin-bottom:10px}
.msg{max-width:340px;white-space:normal}
.blk{padding-top:6px;margin-top:10px;border-top:1px dashed var(--line)}.blk:first-of-type{border-top:0;margin-top:0}
body::before{content:"";position:fixed;inset:0 0 auto;height:env(safe-area-inset-top,0px);z-index:10;background:var(--bg)}
footer{padding:0 20px 32px;font-size:12px;color:var(--muted)}
@media (max-width:1200px){.kpis{grid-template-columns:repeat(3,1fr)}}
@media (max-width:900px){#app{grid-template-columns:1fr}.side{position:static;max-height:260px;border-right:0;border-bottom:1px solid var(--line)}.main{padding:12px 12px 40px}.stick{margin:-12px -12px 8px;padding:0 12px}}
.m-only{display:none}
@media (max-width:900px){
header{flex-direction:column;padding:14px 14px 10px;gap:10px}h1{font-size:18px;line-height:1.3}.sub{font-size:12px;line-height:1.45}
.hd-act{justify-content:flex-start;width:100%}.theme{padding:6px 11px}.m-only{display:inline-block}
.side{display:none}#app.mo-side .side{display:block;max-height:none}
.card,.kpi{padding:12px;border-radius:10px}.card{overflow-x:auto}.grid2{grid-template-columns:1fr;gap:12px}
table{min-width:560px}th,td{padding:6px 7px}.tbl-wrap{max-height:70vh}
th:first-child,td:first-child{position:sticky;left:0;background:var(--card);z-index:2;min-width:130px;max-width:170px;box-shadow:1px 0 0 var(--line)}th:first-child{z-index:3}
table.mx{min-width:0}.msg{max-width:220px}
.card:has(table:not(.mx))::before{content:"⇆ Vuốt ngang bảng để xem thêm cột";display:block;font-size:11px;color:var(--muted);margin:-2px 0 6px}
.sec-h{gap:10px;margin:12px 0}.sec-n{padding:5px 6px}.tab{font-size:12px;padding:5px 9px}
select,input{max-width:100%}.q input{width:100%}
}
@media (max-width:560px){.kpis{grid-template-columns:repeat(2,1fr)}.bar-row{grid-template-columns:96px 1fr 70px}.bar-val .muted{display:none}.grid2,.kw-grid{grid-template-columns:1fr}.kw-row,.pi{grid-template-columns:1fr}.hero-v{font-size:32px}h2{font-size:17px}}
</style></head><body>
<header><div><h1>Meta Ads Intelligence 360° – Campuchia (mỹ phẩm & TPCN)</h1>
<div class="sub">Cập nhật ${vn(C.hom_nay || T.hom_nay)} · Dữ liệu ad đang chạy tới ${vn(C.ngay_moc || T.ngay_moc)} · ${D.length} ad mỹ phẩm / TPCN (trên ${C.so_ad_kho ?? '—'} ad tiếng Khmer trong kho) · Nguồn: Meta Ad Library (SearchAPI), lọc tiếng Khmer, phân loại bằng AI${C.lech_nganh ? ' · ' + C.lech_nganh + ' ad AI xếp khác ngành ban đầu' : ''}</div></div>
<div class="hd-act"><button type="button" class="theme m-only" id="mo-nganh" aria-expanded="false">☰ Lọc theo ngành</button><a class="theme" id="link-chay" href="/form/chay-quet" target="_blank" rel="noopener" hidden>▶ Chạy quét</a><a class="theme" id="link-form" href="/form/chon-tu-khoa" hidden>☑ Chọn từ khoá</a><a class="theme" id="link-n8n" href="/home/workflows" hidden>⚙ n8n</a>
<button type="button" class="theme" id="doi-giao-dien" aria-label="Đổi giao diện sáng / tối"></button></div></header>
<script>if(/^https?:$/.test(location.protocol)){document.getElementById("link-n8n").hidden=false;document.getElementById("link-form").hidden=false;document.getElementById("link-chay").hidden=false;}</script>
<div id="app"><p class="muted" style="padding:20px">Đang tải… (cần bật JavaScript)</p></div>
<footer><b>Cách đọc:</b> số ad là số quảng cáo <b>quan sát được</b> trên Meta Ad Library, không phải doanh số hay chi tiêu (Meta không công bố reach / chi tiêu cho ad thương mại ở Campuchia).
Category, subcategory, nhu cầu, USP, angle, hook, giá do AI đọc từ caption, <b>chưa có người duyệt</b>. N/A = không có dữ liệu.</footer>
<script>window.D360 = ${json(D)};window.CFG360 = ${json(C)};</script>
<script>(function(){var b=document.getElementById("doi-giao-dien"),h=document.documentElement;
function sang(){return h.getAttribute("data-theme")==="light";}
function nhan(){b.textContent=sang()?"☾ Giao diện tối":"☀ Giao diện sáng";}
b.onclick=function(){var t=sang()?"dark":"light";h.setAttribute("data-theme",t);try{localStorage.setItem("giao_dien",t)}catch(e){}nhan();};nhan();})();</script>
<script>${APP}</script>
<script>(function(){var a=document.getElementById("app"),b=document.getElementById("mo-nganh");
function dat(mo){a.classList.toggle("mo-side",mo);b.setAttribute("aria-expanded",mo?"true":"false");b.textContent=mo?"✕ Đóng lọc ngành":"☰ Lọc theo ngành";}
b.onclick=function(){var mo=!a.classList.contains("mo-side");dat(mo);if(mo)a.scrollIntoView({behavior:"smooth"});};
/* dien thoai: chon xong mot nhanh thi dong bang loc */
a.addEventListener("click",function(e){if(window.innerWidth<=900&&e.target.closest(".side .tn,.side .root"))setTimeout(function(){dat(false);},50);});})();</script>
</body></html>`;
return [{ json: { html, ten_file: 'dashboard_' + (C.hom_nay || T.hom_nay) + '.html' } }];
