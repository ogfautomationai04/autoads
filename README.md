# AutoAds – Meta Ads Intelligence cho thị trường Campuchia

Hệ thống tự động thu thập và phân tích quảng cáo **mỹ phẩm** và **thực phẩm chức năng (TPCN)** tiếng Khmer trên Meta Ad Library. Kết quả được đưa lên một dashboard 360° (thị trường, sản phẩm, thông điệp, angle) và vào một vòng lặp để tự tối ưu bộ từ khoá tìm kiếm.

Mọi thứ chạy trên **n8n** trong Docker trên máy nội bộ (`127.0.0.1:5678`).

### Ảnh giao diện

Chụp từ bản chạy thật ngày 28/11/2026 (kho 468 ad, 327 ad thuộc ngành), theo thứ tự các trang của dashboard. Dữ liệu ad lấy từ Meta Ad Library công khai.

**01 · Executive Overview:** số liệu chính, nhận định tự sinh từ số liệu, cây lọc Ngành → Subcategory bên trái. Chọn một nhánh thì mọi trang tính lại cho nhánh đó. Góc phải có các nút **▶ Chạy quét**, **☑ Chọn từ khoá**, **⚙ n8n** (hiện khi mở qua web, ví dụ https://n8n.ogfs.asia) và nút đổi giao diện sáng/tối. Ảnh này chụp ngày 03/12/2026.

![Dashboard – Executive Overview](docs/anh/01_tong_quan.png)

**02 · Market Trend:** tỷ trọng từng ngành trong ad mới 30 ngày so với ad cũ hơn, kèm biểu đồ ad theo tháng.

![Dashboard – Market Trend](docs/anh/06_xu_huong.png)

**03 · Product Intelligence:** Product Win Score theo 6 tiêu chí và bảng xếp hạng sản phẩm.

![Dashboard – Product Intelligence](docs/anh/03_san_pham.png)

**04 · Competitor Intelligence:** Page quảng cáo mạnh nhất (share of voice, ad mới, tuổi ad, hook, angle, định dạng) và ai dẫn đầu từng ngành.

![Dashboard – Competitor Intelligence](docs/anh/07_doi_thu.png)

**05 · Customer Intelligence:** nhu cầu, đối tượng khách hàng và bảng Nhu cầu × Ngành.

![Dashboard – Customer Intelligence](docs/anh/08_khach_hang.png)

**06 · Creative Intelligence:** phân bố angle theo codebook v3.1 và loại hook kèm tuổi ad.

![Dashboard – Creative Intelligence](docs/anh/02_creative_angle.png)

**07 · Pricing & Offer:** phân khúc giá, chiến thuật ưu đãi, giá theo subcategory.

![Dashboard – Pricing & Offer](docs/anh/09_gia_uu_dai.png)

**08 · Key Win & Opportunity:** top 3 sản phẩm với Winning Product / Audience / USP / Angle / Creative / Offer và giả thuyết để test; subcategory có ad chạy lâu nhưng ít người bán.

![Dashboard – Key Win & Opportunity](docs/anh/10_co_hoi.png)

**Phân tích chéo:** chọn hai chiều bất kỳ (ví dụ Nhu cầu × Angle), bấm ô để xem đúng các ad.

![Dashboard – Phân tích chéo](docs/anh/11_phan_tich_cheo.png)

**Bảng Dữ liệu Ads:** mỗi ad có angle chính, angle phụ, trạng thái kiểm (✓✓ hai model đồng ý, ✓ qua kiểm tự động, ⚠ cần xem lại) và loại hook. Rê chuột lên angle để xem câu trích làm bằng chứng.

![Dashboard – Dữ liệu Ads](docs/anh/04_du_lieu_ads.png)

**Form chọn từ khoá** (http://localhost:5678/form/chon-tu-khoa): mỗi từ có nghĩa tiếng Việt, điểm và số ad phù hợp. Ô tick sẵn là danh sách đang dùng. Mục "Từ khoá chung mới" là các từ máy tìm được trong nội dung ad.

<img src="docs/anh/05_form_chon_tu_khoa.png" alt="Form chọn từ khoá" width="560">

**Form Chạy quét** (nút ▶ Chạy quét, `/form/chay-quet`, tiếng Anh): người chạy nhập SearchAPI key và AI API key (không lưu trên server), chọn AI base URL (relay / DeepSeek chính thức / tuỳ chọn) và AI model (Auto / chọn sẵn / tuỳ chọn). URL không phải https tên miền công khai thì lượt chạy dừng, không gửi key.

<img src="docs/anh/12_form_chay_quet.png" alt="Form Run ad scan" width="560">

**Giao diện điện thoại** (màn hình 390px): header xếp dọc, nút **☰ Lọc theo ngành** mở cây lọc, bảng cuộn ngang với cột đầu cố định.

<p>
<img src="docs/anh/13_mobile_dau_trang.png" alt="Mobile – đầu trang" width="260">
<img src="docs/anh/14_mobile_loc_nganh.png" alt="Mobile – lọc theo ngành" width="260">
<img src="docs/anh/15_mobile_bang.png" alt="Mobile – bảng cuộn ngang" width="260">
</p>

---

## 1. Hệ thống làm gì

```
Từ khoá (do người chọn) ─► SearchAPI (Meta Ad Library, country=KH, ad mới nhất)
   ─► lọc ad tiếng Khmer ─► bỏ ad đã có trong kho ─► chia đều tối đa N ad cho các từ khoá
   ─► Puppeteer kiểm ID còn trên Ad Library và có phân phối ở Campuchia (tuần tự, ≥15 giây/ad)
   ─► DeepSeek phân loại: ngành, subcategory, nhu cầu, USP, hook, angle, giá, ưu đãi
   ─► kho ads_master.json ─► dashboard 360° HTML (+ Google Sheet nếu cấu hình)
   ─► chấm điểm từ khoá + AI tìm từ khoá chung mới ─► máy chọn sẵn top 20 ─► người tick chọn trên form ─► lượt quét sau
```

### 1.1 Tối ưu angle (lý lẽ bán hàng)

**Angle** là lý lẽ mà quảng cáo dùng để thuyết phục khách mua hoặc tin sản phẩm. Hệ thống dùng codebook v3.1 gồm 10 nhãn:

| Mã | Ý nghĩa | Mã | Ý nghĩa |
|---|---|---|---|
| PAIN | Vấn đề / nỗi đau | EXPERT | Chuyên gia xác nhận |
| RESULT | Kết quả cụ thể | TRUST | An toàn / chứng nhận / nguồn gốc |
| BENEFIT | Công dụng chung | OFFER | Ưu đãi / giá |
| INGRED | Thành phần / cơ chế | EMOTION | Cảm xúc / hình ảnh |
| SOCIAL | Bằng chứng xã hội | NOINFO | Không đủ thông tin |

- **Nhiều nhãn trên một ad:** mỗi ad có một nhãn chính và các nhãn phụ.
- **Bắt buộc câu trích:** mỗi nhãn phải kèm một câu trích nguyên văn từ caption.
- **Quy tắc chọn nhãn chính:**
  1. Lý lẽ ở câu đầu và được triển khai trong thân bài.
  2. Nếu chưa phân định: lý lẽ chiếm nhiều chữ nhất.
  3. Nếu vẫn hòa: theo thứ tự ưu tiên OFFER > EXPERT > SOCIAL > INGRED > TRUST > PAIN > RESULT > EMOTION > BENEFIT.
  4. Hashtag không được tính là lý lẽ.
- **Kiểm tự động:** mã nhãn phải thuộc danh mục, câu trích phải có thật trong caption, nhãn chính không được trống.
  - Qua kiểm: `da_kiem_tu_dong` (✓ trên dashboard).
  - Trượt kiểm: `can_xem_lai` (⚠).
- **Kho cũ được gán bằng 2 model Claude (Haiku và Sonnet) độc lập:**
  - Đồng thuận nhãn chính **80%** (kappa 0.76) trên 228 creative.
  - Ở bộ 30 ad thử, đồng thuận tăng từ 57% khi dùng 1 nhãn lên 90% khi dùng codebook v3.1.
  - Ad hai model cùng nhãn chính được ghi `dong_thuan` (✓✓).
- **Dashboard, bảng Dữ liệu Ads:** hiện nhãn chính, nhãn phụ và trạng thái; rê chuột lên nhãn để xem câu trích.
- **Giới hạn:** chưa có người gán nhãn để đo độ chính xác thật. Hai model đồng ý với nhau chỉ cho thấy nhãn ổn định, chưa chứng minh nhãn đúng.

### 1.2 Vòng lặp tối ưu từ khoá (human-in-the-loop)

- **Cuối mỗi lượt quét**, hệ thống chấm điểm mọi từ khoá trong kho trên thang 100:

  **Điểm = 50 × tỷ lệ ad phù hợp + 30 × min(số ad phù hợp ÷ 30, 1) + 20 × min(ad phù hợp mới trong 60 ngày ÷ 10, 1)**

- **Quy tắc đề xuất:**
  - Từ mới cần có ít nhất 2 ad phù hợp.
  - Từ đang dùng mà kho còn dưới 5 ad được giữ lại để đo tiếp.
  - Tối đa 30 đề xuất.
- **Tìm từ khoá chung mới** (cùng lúc chấm điểm):
  1. DeepSeek đọc 60 caption ad phù hợp (lấy đều theo subcategory, ưu tiên ad mới) và gợi ý tối đa 20 từ tìm kiếm chung chưa dùng: nhóm sản phẩm, thành phần, công dụng, vấn đề da/sức khoẻ. Không lấy tên thương hiệu, shop, giá.
  2. Code kiểm bằng kho: chỉ giữ từ có trong caption của **≥ 3 ad phù hợp** và **≥ 60%** số ad chứa từ đó là ad phù hợp. Giữ tối đa 10 từ, xếp theo số ad phù hợp.
  3. Máy **không tự chọn** từ mới (chưa thử trên Meta, tốn phí SearchAPI); chúng hiện ở mục riêng trên form.
  - Chi phí khoảng $0.01 mỗi lượt. Lỗi AI thì bỏ qua bước này, phần chấm điểm vẫn chạy.
  - Lưu ý: kho chỉ có ad tìm được bằng từ khoá cũ, nên số đếm là bằng chứng gián tiếp. Muốn biết từ mới tốt thật phải quét thử một lượt.
- **Máy chọn sẵn top 20** và ghi vào `output/tu_khoa/keyword_chon.json`. Lượt quét sau đọc file này lúc chạy.
- **Người tick chọn** trên form có link cố định **http://localhost:5678/form/chon-tu-khoa**:
  - Mỗi từ là một ô tick kèm **bản dịch tiếng Việt**, điểm và số ad phù hợp. Ô đã tick sẵn là danh sách đang dùng.
  - Từ Khmer chưa có trong từ điển sẽ được DeepSeek dịch rồi lưu vào `output/tu_khoa/dich_tu_khoa.json`.
  - Tên sản phẩm/thương hiệu chỉ là gợi ý, máy không tự chọn vì mỗi từ tốn phí SearchAPI.
  - Có ô gõ thêm từ khác.
- **Lịch sử:** mỗi lượt lưu `de_xuat_<thời điểm>.json` và `chon_<thời điểm>.json`.

### 1.3 Quét thử 10 từ khoá mới (28/11/2026)

Một lượt quét chỉ dùng 10 từ khoá chung máy tìm được: tối đa 30 ad, chia đều khoảng 3 ad mỗi từ. Thời gian 21 phút 49 giây, 10 request SearchAPI.

- **Kết quả chung:** thêm 30 ad mới vào kho (408 → 438). **22/30 ad phù hợp (73%)**, cao hơn tỷ lệ của kho cũ (272/408, 67%).
- **Theo từng từ** (một ad có thể khớp nhiều từ nên tổng lớn hơn 30):

| Từ khoá | Nghĩa | Ad mới | Phù hợp | Nhóm sản phẩm tìm được | Nhận xét |
|---|---|---|---|---|---|
| ក្រពះ | dạ dày | 6 | 6 | dạ dày, men vi sinh, bổ khớp, sinh lý | Tốt nhất, vào top 7 đề xuất (68 điểm) |
| មុខជាំ | mặt thâm | 4 | 4 | sữa rửa mặt, mỹ phẩm, phụ khoa | Tốt |
| ភ្លឺថ្លា | sáng mịn | 3 | 3 | serum, collagen | Tốt |
| ពោះវៀន | đường ruột | 3 | 3 | dạ dày, men vi sinh | Tốt |
| ស្នាមអុចខ្មៅ | vết thâm đen | 3 | 3 | collagen | Tốt |
| សំណើម | độ ẩm | 5 | 4 | serum, dưỡng thể, rạn da | Khá |
| ឈឺសន្លាក់ | đau khớp | 3 | 2 | bổ khớp | Khá |
| ឡេលាបខ្លួន | kem dưỡng thể | 3 | 2 | sữa tắm, collagen | Khá |
| គេងមិនលក់ | khó ngủ | 4 | 2 | men vi sinh, phụ khoa | Yếu, lẫn ad ngoài ngành |
| ប្រូបាយអូទិក | probiotic (chữ Khmer) | 3 | 0 | – | Bỏ; dùng `probiotic` chữ Latin tốt hơn |

- **Đọc đúng:** mỗi từ mới chỉ có 3–6 ad nên kết luận còn yếu; đa số được gắn "chưa đủ dữ liệu" và giữ lại để đo tiếp. Từ khoá mới mở thêm nhóm **dạ dày / đường ruột / khớp** mà bộ từ cũ hầu như không có.
- **Vòng sau:** máy tiếp tục tìm từ mới từ kho đã lớn hơn, ví dụ ស្បូន (tử cung), ទល់លាមក (táo bón), មានផ្ទៃពោះ (mang thai). Từ quá chung như សុខភាព (sức khoẻ) cần người lọc bỏ.

### 1.4 Quét với 15 từ khoá (10 cũ + 5 mới tốt, 28/11/2026)

Người chọn giữ 10 từ cũ và thêm 5 từ tốt ở mục 1.3: ក្រពះ, មុខជាំ, ភ្លឺថ្លា, ពោះវៀន, ស្នាមអុចខ្មៅ. Lượt quét tối đa 30 ad (khoảng 2 ad mỗi từ), chạy 22 phút 23 giây, không bị chặn.

- **Kết quả chung:** thêm 30 ad (438 → 468), **22/30 phù hợp (73%)**.
- **Theo từng từ** (ad phù hợp / ad mới):
  - Mạnh: ភ្លឺថ្លា 5/7, ពោះវៀន 4/4, vitamin 3/3.
  - Đều 2/2: អាហារបំប៉ន, serum, ខូឡាជែន, ក្រែមសំណើម, collagen, អរម៉ូនស្ត្រី, ក្រពះ, មុខជាំ.
  - Trung bình: ស្នាមអុចខ្មៅ 2/3, សម្រស់ 1/2.
  - Kém lượt này: ស្បែក (da) 0/2, កាល់ស្យូម (canxi) 0/2.
- **Điểm từ khoá sau lượt:** 5 từ mới đứng ngang từ cũ: ក្រពះ hạng 6 (74 điểm), ពោះវៀន hạng 7 (71), មុខជាំ hạng 10 (68), ភ្លឺថ្លា hạng 13 (64), ស្នាមអុចខ្មៅ hạng 16 (56,7). កាល់ស្យូម tụt từ 59 xuống 39 điểm, nên cân nhắc bỏ.
- **Từ mới máy tìm cho vòng sau:** អាចម៍រុយ (tàn nhang) 11/12, ទល់លាមក (táo bón) 8/8, ជាតិពុល (độc tố) 8/9, ស្នាមជាំ (vết thâm) 8/11, ក្តៅក្រហាយ (nóng rát dạ dày) 6/6, ហើមពោះ (đầy bụng) 4/4.
- **Đọc đúng:** mỗi từ chỉ 2–3 ad mỗi lượt nên số liệu còn mỏng; cần thêm vài lượt hoặc tăng `so_id_kiem_toi_da` để kết luận chắc hơn.

---

## 2. Các workflow n8n

Workflow được sinh bằng `n8n/workflows/build_workflow.py` từ code trong `n8n/workflows/src/`.

| Workflow (ID) | Chạy | Việc làm |
|---|---|---|
| **Demo – Meta Ads ad tiếng Khmer** (`QoLqyIWCzfbxS9vb`) | Chạy tay; có sẵn lịch 07:00 nhưng đang tắt | Luồng chính ở mục 1, kết thúc bằng chấm điểm từ khoá |
| **Form chọn từ khoá (tick chọn)** (`formChonTuKhoa1`) | Luôn bật (Form Trigger) | Trang tick chọn có bản dịch, ghi `keyword_chon.json` |
| **Tối ưu từ khoá (vòng lặp, người chọn)** (`toiUuTuKhoa0001`) | Chạy tay | Chấm điểm lại từ kho mà không quét, ví dụ sau khi sửa kho |
| **Phân tích sâu bằng AI** (`phanTichSau0001`) | Chạy tay | Bổ sung subcategory, USP, hook, angle v3.1… cho ad đã có trong kho |
| **Dựng lại dashboard & Google Sheet** (`dungLaiDashboard1`) | Chạy tay | Dựng lại dashboard từ kho, không gọi API |
| **Nạp dữ liệu POC** | Chạy tay | Nạp 375 ad của đợt POC 18/11 vào kho |
| **[NGỪNG] Lấy tương tác** | – | Ngừng từ 26/11 vì quá chậm (khoảng 7 phút/Page) |
| `test_*` | Chạy tay | Các workflow thử nghiệm |

**Cấu hình chính** nằm trong `n8n/workflows/src/cau_hinh.js`:
- `so_id_kiem_toi_da`: hiện là 30 ad mỗi lượt.
- `so_trang_toi_da`: số trang SearchAPI mỗi từ khoá.
- `tu_ngay`: chỉ lấy ad trong 2 ngày gần nhất.
- `google_sheet_id`, model AI, trọng số Win Score.

---

## 3. Chi phí và thời gian

### 3.1 Đơn giá

| Dịch vụ | Giá |
|---|---|
| SearchAPI (Meta Ad Library) | **Bán theo gói tháng**: Developer $40/tháng cho 10.000 request; đơn giá quy đổi $4/1.000 request |
| DeepSeek (`deepseek-v4.1-flash` qua relay `api.vilao.ai`) | Tạm tính theo giá DeepSeek chính thức: $0.30/1 triệu token vào, $1.20/1 triệu token ra. Khoảng $0.0013 mỗi ad |
| Puppeteer, n8n, Docker | $0, chạy trên máy công ty |

### 3.2 Chi phí và thời gian thực tế (27/11/2026)

| Lượt chạy | Chi phí (đơn giá) | Thời gian |
|---|---|---|
| Quét 14 từ khoá, kiểm 30 ad (thu 356 ad, 290 ad tiếng Khmer, kho tăng lên 408) | $0.096 (SearchAPI $0.056, AI $0.04) | 23 phút 25 giây |
| Quét 10 từ khoá, kiểm 3 ad | $0.045 | 2 phút 44 giây |
| Thử 8 từ khoá mới (1 trang mỗi từ) | khoảng $0.03 | khoảng 1 phút |
| Gán angle v3.1 bằng DeepSeek cho 261 ad | khoảng $0.25 (ước tính) | 1 phút 45 giây |
| Chấm điểm từ khoá, dựng dashboard | $0 | 2–5 giây |
| Mở form từ khoá, dịch từ mới | gần $0 | vài giây |

**Vì sao một lượt quét lâu:** mỗi ad được kiểm mất khoảng **47 giây** (Puppeteer mở trang, AI phân loại, rồi chờ 15 giây theo giới hạn đã duyệt). SearchAPI và AI chỉ mất vài giây.

### 3.3 Ước tính khi chạy hằng ngày

| Cấu hình | Thời gian mỗi ngày | Chi phí mỗi tháng |
|---|---|---|
| **Hiện tại:** 10–14 từ, 1 trang mỗi từ, kiểm 30 ad | khoảng 25 phút | **khoảng $42** (gói SearchAPI $40, AI khoảng $2) |
| Kiểm 100 ad mỗi lượt (trần đã duyệt) | khoảng 80 phút | khoảng $42–45 |
| Quét đầy đủ hằng ngày | vài giờ | khoảng $252 (gói BigData $250) |

Gói $40 có 10.000 request, trong khi cách chạy hiện tại chỉ dùng khoảng 400–1.300 request mỗi tháng. Vì vậy thêm từ khoá gần như không tốn thêm tiền; giới hạn thật là **thời gian**.

### 3.4 Nếu thay DeepSeek bằng 2 model Claude (Haiku, Sonnet)

Đơn giá API trực tiếp của Anthropic (USD cho 1 triệu token):

| Model | Token vào | Token ra | Đọc từ cache |
|---|---|---|---|
| Claude Haiku 5.5 (`claude-haiku-5-5`) | $0.10 *(prompt ≤100K token; trên mức đó $0.50)* | $0.50 *(trên 100K: $2.50)* | – |
| Claude Sonnet 5.5 (`claude-sonnet-5-5`) | $2.00 | $10.00 | $0.10 |
| *So sánh: DeepSeek hiện dùng* | *$0.30* | *$1.20* | – |

**Chi phí mỗi ad (ước tính):**
- Lượng token lấy theo số đo thật của DeepSeek: phân loại đầy đủ hằng ngày khoảng 3.200 token vào và 430 token ra; chỉ gán angle khoảng 2.200 vào và 225 ra.
- **Hai điểm có thể làm số thật khác:**
  - Bộ đếm token của Claude khác DeepSeek, nhất là với chữ Khmer, nên số token thật có thể cao hơn. Cần đo bằng `count_tokens` trước khi chốt.
  - Cả hai model mặc định có bật "suy nghĩ", và token suy nghĩ tính phí như token ra. Cột "có suy nghĩ" tính thêm khoảng 500 token ra mỗi ad.

| Việc | Haiku 5.5 | Sonnet 5.5 | Haiku + Sonnet (check chéo) | DeepSeek (đang dùng) |
|---|---|---|---|---|
| Phân loại 1 ad, không suy nghĩ | $0.0005 | $0.011 | $0.011 | $0.0013 (đo thật) |
| Phân loại 1 ad, có suy nghĩ | $0.0008 | $0.016 | $0.017 | – |
| Gán lại angle cho 281 ad trong kho | khoảng $0.10 | khoảng $1.90 | khoảng $2.00 | khoảng $0.25 |
| **Lượt quét 30 ad** | **$0.02–0.03** | **$0.32–0.48** | **$0.34–0.51** | $0.04 |
| **Mỗi tháng** (30 ad/ngày = 900 ad) | **$0.5–0.7** | **$10–14** | **$10–15** | khoảng $2 |

**Tổng chi phí mỗi tháng khi chạy hằng ngày** (đã cộng gói SearchAPI $40):

| Phương án | Chi phí mỗi tháng |
|---|---|
| Chỉ Haiku | khoảng **$41** |
| Chỉ Sonnet | khoảng **$50–54** |
| Haiku + Sonnet check chéo mọi ad | khoảng **$50–55** |
| DeepSeek (hiện tại) | khoảng $42 |

**Cách giảm chi phí khi dùng Claude:**
- **Tắt hoặc giảm suy nghĩ:** đây là việc phân loại ngắn nên đặt `effort: "low"`. Với Haiku 5.5 có thể tắt hẳn suy nghĩ ở mức effort `high` trở xuống; với Sonnet 5.5 dùng `thinking: {type: "between_tools"}`.
- **Cache prompt:** codebook và hướng dẫn (khoảng 2.000 token) giống nhau ở mọi ad. Cache phần này giúp Sonnet chỉ tốn $0.10 thay vì $2 cho mỗi triệu token đó, giảm khoảng 35% chi phí mỗi ad.
- **Batch API:** gán lại angle cho cả kho không cần kết quả ngay, nên chạy qua Message Batches để được **giảm 50%**.
- **Check chéo có chọn lọc:** Haiku gán mọi ad, Sonnet chỉ chạy lại các ad trượt kiểm tự động (khoảng 10–20%). Theo ước tính, chi phí AI khoảng $1.5–3.5 mỗi tháng mà vẫn có lớp kiểm thứ hai.

**Ghi chú:**
- Lần gán 228 creative bằng Haiku và Sonnet trong dự án này chạy qua Claude Code, không tính phí theo API nên không có số liệu chi phí riêng. Bảng trên là chi phí nếu chạy qua API trong n8n.
- Giá Claude ở trên là giá API trực tiếp của Anthropic. Qua Amazon Bedrock hay Google Vertex AI giá có thể khác.

---

## 4. Cài đặt và chạy

Yêu cầu: Docker Desktop, Git, Python 3.11 trở lên.

```powershell
# 1. Build image n8n + Puppeteer (Chromium, font Khmer) - chỉ làm 1 lần
powershell -ExecutionPolicy Bypass -File docker\build_image.ps1

# 2. Tạo file .env và điền N8N_ENCRYPTION_KEY (giữ cố định; mất key là mất credential)
cd n8n
Copy-Item .env.example .env

# 3. Chạy n8n
docker compose up -d          # mở http://localhost:5678 và tạo tài khoản owner

# 4. Sinh workflow từ code rồi import vào n8n
python workflows\build_workflow.py
docker exec n8n n8n import:workflow --input=/home/node/.n8n-files/workflows/demo_meta_ads_kh.json
docker exec n8n n8n import:workflow --input=/home/node/.n8n-files/workflows/form_chon_tu_khoa.json
docker exec n8n n8n publish:workflow --id=formChonTuKhoa1     # bật form chọn từ khoá
```

5. Trong n8n, tạo 2 credential kiểu **Bearer Auth**, đặt tên `searchapi` (key SearchAPI) và `deepseek` (key AI). Gắn chúng vào các node HTTP nếu ID credential khác với ID trong `build_workflow.py`.
6. Chạy workflow **Demo – Meta Ads** bằng nút Execute. Kết quả nằm ở:
   - `n8n/output/kho/ads_master.json`: kho ad.
   - `n8n/output/dashboard/dashboard_moi_nhat.html`: dashboard.
   - `n8n/output/demo/`: kết quả, nhật ký và chi phí từng lượt.
   - `n8n/output/tu_khoa/`: đề xuất và lựa chọn từ khoá.

Tắt n8n: `docker compose stop`. Sao lưu: volume `n8n_data` và file `.env`.

### 4.1 Chạy trên Google Cloud (Compute Engine)

Chuyển nguyên bản đang chạy trên máy (workflow, credential, tài khoản n8n, kho ad, từ khoá) lên một VM.

- **VM:** `e2-medium` (2 vCPU, 4 GB RAM), Debian 12, đĩa 30 GB, vùng `asia-southeast1` (Singapore). Ước tính khoảng **$30–35/tháng** khi chạy liên tục; tắt VM khi không dùng thì chỉ trả tiền đĩa (khoảng $3/tháng).
- **Bảo mật:** n8n chỉ mở trong VM (cổng 127.0.0.1:5678), không mở cổng ra internet. Vào n8n qua đường hầm SSH của `gcloud`. Thư mục `bi_mat/` (phiên Facebook) và `evidence/` không được đưa lên.
- **Cần trước:** cài [Google Cloud CLI](https://cloud.google.com/sdk/docs/install), chạy `gcloud auth login`, có project đã bật billing, Docker Desktop đang chạy trên máy.

```powershell
powershell -ExecutionPolicy Bypass -File deploy\gcp\trien_khai.ps1 -Project <project-id>   # tạo VM, build image, chép dữ liệu
powershell -ExecutionPolicy Bypass -File deploy\gcp\mo_n8n.ps1                             # mở http://localhost:5679
```

**Mở public qua tên miền** (đang dùng: **https://n8n.ogfs.asia**, đi qua Cloudflare):

1. IP tĩnh của VM: `34.87.103.137` (`autoads-n8n-ip`). Bản ghi A của tên miền trỏ về IP này.
2. VM gắn tag `http-server`, `https-server` (mở cổng 80/443). Caddy (`n8n/caddy/Caddyfile`) tự lấy chứng chỉ Let's Encrypt.
   - `https://n8n.ogfs.asia/` (và `/dashboard`): **dashboard 360 mới nhất**, không cần đăng nhập. Góc phải có nút **⚙ n8n** (vào editor, cần đăng nhập) và **☑ Chọn từ khoá** (form, cần mật khẩu Basic Auth). Hai nút chỉ hiện khi mở qua web, không hiện khi mở file HTML trên máy.
   - Mọi đường dẫn khác chuyển vào n8n. Trang gắn `noindex`, `robots.txt` chặn máy tìm kiếm.
   - **Server không giữ key API nào** (đã xoá credential `searchapi`, `deepseek`, `scrapecreators` ngày 02/12/2026). Muốn quét: bấm **▶ Chạy quét** trên dashboard → form `/form/chay-quet` → form tiếng Anh: nhập **SearchAPI key**, **AI API key**, chọn **AI base URL** (relay `api.vilao.ai/v1`, DeepSeek chính thức `api.deepseek.com`, hoặc URL tuỳ chọn) và **AI model** (Auto, `deepseek-v4.1-flash`, `deepseek-chat`, `deepseek-reasoner` hoặc tuỳ chọn) → **Run**. URL tuỳ chọn phải là `https://` với tên miền công khai (không IP, localhost, mạng nội bộ); sai thì lượt chạy dừng ngay, không gửi key đi đâu. Workflow `chayQuetNhapKey1` chạy toàn bộ luồng (tìm ad → kiểm ID → AI → kho → dashboard → đề xuất từ khoá), lấy key thẳng từ form làm header `Authorization`; key không lưu thành credential và workflow tắt lưu lịch sử lần chạy. Không bấm chạy lần hai khi lượt trước chưa xong (khoảng 25 phút).
3. Trên VM: `bash autoads/deploy/gcp/mo_public.sh n8n.ogfs.asia`. Script ghi tên miền vào `.env`, dựng lại workflow với link form public và **bắt đăng nhập form**, rồi bật n8n + Caddy.
4. Việc người quản trị tự làm trong n8n: bật xác thực 2 lớp cho tài khoản owner; tạo credential **Basic Auth** (tên + mật khẩu cho form), gắn vào node "Mở form chọn từ khoá" của workflow "Form chọn từ khoá", rồi bật workflow. Chưa gắn thì form tắt (404).

Script chạy lại được: VM đã có thì bỏ qua bước tạo, chỉ cập nhật code và chép lại dữ liệu. Tắt / bật VM: `gcloud compute instances stop|start autoads-n8n --zone=asia-southeast1-b`.

---

## 5. Giới hạn vận hành (đã được pháp chế duyệt)

- Kiểm từng ad tuần tự, **cách nhau ít nhất 15 giây**, **tối đa 100 ID** mỗi lượt.
- Không đăng nhập Ad Library, không vượt captcha. **Gặp captcha hoặc trang đăng nhập thì dừng** và ghi đủ nhật ký.
- n8n chỉ mở trên `127.0.0.1`, không public ra mạng.
- Phiên đăng nhập Facebook (thư mục `n8n/bi_mat/`, tài khoản riêng do pháp chế duyệt) **không được đưa lên repo**.

---

## 6. Cấu trúc thư mục

```
docker/                       build image n8n + Puppeteer (patch thêm font Khmer)
n8n/docker-compose.yml        dịch vụ n8n (cổng 5678 chỉ trên máy)
n8n/.env.example              mẫu biến môi trường
n8n/workflows/build_workflow.py   sinh toàn bộ workflow JSON
n8n/workflows/phan_tich_spec.py   danh mục ngành/subcategory, codebook angle, prompt AI
n8n/workflows/src/*.js        code các node: cấu hình, lọc Khmer, Puppeteer, AI, kho, dashboard,
                              chấm điểm từ khoá, form tick chọn, dịch từ khoá
n8n/workflows/*.json          workflow đã sinh (import vào n8n)
n8n/toi_uu_angle/             dữ liệu gán nhãn angle (2 model, bộ kiểm 40 ad) và script so sánh
n8n/toi_uu_keyword/           công cụ chấm điểm từ khoá chạy ngoài n8n (dự phòng)
n8n/dang_nhap/                lưu phiên Facebook bằng Edge (chỉ dùng cho tính năng tương tác đã ngừng)
n8n/puppeteer/, n8n/probe/, tools/pptr/   script kiểm Ad Library bằng Puppeteer (giai đoạn POC)
scripts/                      script POC (SearchAPI, lọc Khmer, AI, engagement), keywords.csv
```

**Không có trong repo** (xem `.gitignore`): `n8n/output/` (kho, dashboard, kết quả), `evidence/` (dữ liệu thô POC), `n8n/bi_mat/` (phiên đăng nhập), `.env`, `node_modules/`, đáp án bộ kiểm mù 40 ad, bản clone `n8n-nodes-puppeteer` (tạo lại bằng `docker/build_image.ps1`).

---

## 7. Hạn chế và việc tiếp theo

- **Angle:** chưa đo được độ chính xác thật. Cần người gán 40 ad trong bộ kiểm mù. Hook chưa được gán lại theo bộ mã mới.
- **Từ khoá:**
  - Điểm phản ánh chất lượng ad trong kho, chưa phải hiệu quả kinh doanh.
  - Từ mới mới có 2–3 ad mỗi từ, cần thêm 3–5 lượt quét để so sánh công bằng.
  - Mẫu nhỏ đang được điểm tỷ lệ quá cao; nên làm mượt tỷ lệ (Bayes) và thêm điểm "ad độc nhất".
  - Từ Khmer cho các danh mục mới do AI soạn, chưa có người đọc Khmer xác nhận.
- **Vận hành:**
  - Form chỉ mở được trên máy chạy n8n.
  - Bước chấm điểm ở cuối lượt quét chưa chạy thật lần nào; cùng đoạn code đó đã chạy đúng khi chạy tay.
  - Google Sheets cần tạo credential OAuth trước khi dùng.
