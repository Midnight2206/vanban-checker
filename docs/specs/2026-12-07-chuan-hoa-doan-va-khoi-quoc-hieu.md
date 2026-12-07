# Spec: Chuẩn hóa đoạn và dựng lại khối quốc hiệu — V1

Trạng thái: kế hoạch, chưa triển khai. Khánh Trần chốt (a) lúc 19:12 và (b)(c) lúc 19:13 ngày 2026-12-07, giờ Việt Nam.

Nhánh tài liệu tách từ `origin/main` tại `16ea07ae5f901096d409f5ff752b15793ad22616` (merge PR #17, 17:34 cùng ngày, giờ Việt Nam). Checkout `feat/docker-compose` của phiên này đứng ở `86830467`, kém `origin/main` 9 commit (PR #13 đến #17). Chín commit đó không đổi `backend/app/`. UI trên `main` đã có cột bước trong `frontend/src/components/step-column.tsx`.

Tài liệu này không sửa mã ứng dụng, không đụng PR #18 (`cursor/workspace-scroll-02c9`), không merge.

## Objective

Người soạn, trên máy tính, đưa một `.docx` đã có khối quốc hiệu và nhận bản chỉ đổi định dạng: đoạn thân hết tab đầu dòng, dòng đầu thụt theo đúng bộ quy chuẩn đang chọn, đề mục không thụt, khối quốc hiệu / tiêu ngữ / cơ quan được dựng lại khi đủ tin cậy. Báo cáo JSON nói việc đã làm, việc cần xem tay, và điểm tin cậy. Tệp gốc không bị ghi đè.

Thành công: năm test bắt buộc xanh (tab, dấu cách, khối quốc hiệu hỏng, văn bản không có quốc hiệu, đề mục lẫn trong thân); `POST /api/analyze` và `POST /api/fix` giữ nguyên hợp đồng; cỡ chữ và thụt đọc từ pack, không có hằng số 1,27 cm hay 12–14 trong engine.

## Commands

```bash
cd backend && python3 -m pytest -q
cd frontend && npx tsc --noEmit
cd frontend && npm run build
```

LibreOffice không nằm trong lệnh pytest. Job CI của image converter chỉ chạy khi đụng `docker/converter/` hoặc workflow, mô tả ở mục LibreOffice.

## Hiện trạng đã đọc

Các file dưới đây có trên `origin/main`. Không bịa thêm file đang tồn tại.

- `backend/app/engine/fixer.py`: `fix_docx_bytes(data, standard, selected_rules) -> bytes` mở bản sao `Document(BytesIO(data))`, sửa lề, phông, cỡ, căn, khoảng sau, thụt, giãn dòng, rồi ba luật còn đổi ký tự khi được chọn (`date_format`, `extra_whitespace`, `national_motto`). Thụt thân đặt `first_line_indent` bằng `standard.first_line_indent_mm_default` và không xóa tab đầu dòng. Không đụng ô bảng. Trả bytes mới, không ghi đường dẫn tệp tải lên.
- `backend/app/engine/roles.py`: `classify_paragraphs(doc, standard)`, `component_ids_in_text`, `component_format`, `ParagraphRole`, `DATE_PATTERN`. Module này không chứa mm, pt, hay câu quốc hiệu. Vai `issuing_agency` có trong enum và không được gán.
- `backend/app/engine/analyzer.py`: `analyze_docx_bytes` gọi `classify_paragraphs`. Luật `first_line_indent` chỉ trên vai `body`, khoảng lấy từ pack. Quốc hiệu chỉ kiểm khi đoạn đã chứa cụm. Bảng được quét để biết thành phần có mặt (`_components_in_tables`); chữ trong ô không bị sửa. Không có nhận đề mục theo style, outline, hay regex.
- `backend/app/standards/base.py`: `DocumentStandard` có `first_line_indent_mm_min/max/default`, `body_size_pt_*`, `font_name`, `national_motto_top`, `national_motto_sub`, `national_name_markers`, `national_motto_markers`, và các `ComponentFormat`.
- `backend/app/standards/nd30_2020.py`: id `nd30_2020`. Thụt 10–12,7 mm, đích sửa 12,7 mm. Thân 13–14, đích 14. Quốc hiệu 12–13, đích 13, đậm. Tiêu ngữ 13–14, đích 14, đậm. Không có trường cỡ cơ quan chủ quản hay tên đơn vị.
- `backend/app/standards/bqp.py`: id `bqp_tt68_2023`. `TT68_RULES.body.indent_mm` là `(10, 12.7)`, đích trên `DocumentStandard` là 12,7 mm. Thân 14. Quốc hiệu, tiêu ngữ, cơ quan chủ quản, cơ quan ban hành đều 13 pt (`mục II.1.a`, `II.1.b`, `II.2.b`). Tiêu ngữ và tên đơn vị có khoảng `underline`, không phải một số duy nhất. `open_points` còn ba mục, test `test_open_points_stay_unspecified` khóa chúng. `BQP_STANDARD` không chép `national_name_format` từ NĐ 30.
- `backend/app/standards/__init__.py`: registry chỉ có `nd30_2020` và `bqp_tt68_2023`. Chưa có module QĐ 207 hay QĐ 399 + HD 05.
- `backend/app/main.py`: `POST /api/analyze` (file, `standard_id` mặc định `nd30_2020`) trả JSON phân tích. `POST /api/fix` (file, `standard_id`, `rules`) trả nguyên tệp `.docx`. Trần tải lên `MAX_UPLOAD_BYTES` = 15 MiB. `_validate_docx` trả câu tiếng Việt cố định.
- `docker-compose.yml`: service `backend` và `frontend`. Cổng host theo `BACKEND_PORT` (mặc định 8000) và `FRONTEND_PORT` (mặc định 3000). `backend/Dockerfile` là `python:3.12-slim`, user `appuser` uid 10001, không cài LibreOffice.
- Trên máy Mac của dự án, cổng 8000, 3000 và 8080 thuộc quanluong-app. vanban-checker chạy 4100 và 4101 qua biến môi trường. Repo vẫn để mặc định 3000/8000. Plan này không đổi hai mặc định đó.

Bốn điểm PR #6 chưa chốt, nằm trong cách gán vai hiện tại, không mở lại:

1. Quốc hiệu «bên phải trang đầu» không phải một căn lề đoạn. Tiêu ngữ và số ký hiệu đang được sửa về căn giữa trang khi người dùng chọn luật đó.
2. Chữ ký là đoạn ngắn căn phải, trần 80 ký tự. 80 không có trong nghị định.
3. Dòng «Kính gửi» giữ vai `unknown`.
4. Dòng in hoa ở phần đầu giữ `unknown`. Không báo thiếu tên cơ quan hay trích yếu, không sửa cỡ những dòng đó.

## Spec gốc

Giữ nguyên lời yêu cầu, rồi mục «Đã chốt» ghi chỗ Khánh đã thay.

### Tính năng 1: chuẩn hóa đoạn, đề mục, tab, thụt dòng đầu

1. Với `.docx`, giữ `w:p`. Ngắt mềm `w:br` là xuống dòng trong cùng đoạn. Với chữ thuần, `\n` là ranh giới đoạn.
2. Tab đầu dòng: đoạn thân bắt đầu bằng một hoặc nhiều tab (hoặc dấu cách dùng để thụt) thì xóa chúng và đặt `first_line_indent`. Không chỉnh độ dài tab.
3. Giá trị thụt: mặc định 1,27 cm, cấu hình trong khoảng 1–1,27 cm. Đặt `left_indent = 0`.
4. Nhận đề mục: style hoặc outline có sẵn, hoặc regex cấu hình được (ví dụ `^(Điều\s+\d+|Chương\s+[IVX]+|[IVX]+\.|\d+\.)`). Đề mục không thụt dòng đầu và dùng một style chung.
5. Tab giữa dòng (chữ ký, nơi nhận): không xóa. Cảnh báo trong báo cáo: «cần kiểm tra thủ công».
6. Không đổi câu chữ. Chỉ định dạng. Giữ bảng, ảnh, danh sách đánh số, đầu trang và chân trang.

### Tính năng 2: dựng lại quốc hiệu / tiêu ngữ / khối cơ quan

1. Nhận diện: quét vài đoạn đầu và bảng đầu, tìm «CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM» và «Độc lập - Tự do - Hạnh phúc». Khớp gần: không phân biệt hoa thường, gộp dấu cách thừa, chấp nhận gạch `-`, `–`, `—`.
2. Lấy chữ thuần: cơ quan chủ quản, tên đơn vị, và nếu có thì số/ký hiệu, địa danh, ngày. Bỏ định dạng gốc.
3. Dựng bảng không viền, hai cột. Trái: cơ quan chủ quản (không đậm), tên đơn vị (chữ hoa, đậm, gạch ngắn dưới). Phải: quốc hiệu (chữ hoa, đậm), tiêu ngữ (đậm, hoa chữ đầu mỗi từ, gạch dài bằng dòng gạch chân). Gạch là viền dưới đoạn hoặc hình đoạn thẳng, không phải gạch chân ký tự. Times New Roman, cỡ 12–14 lấy từ cấu hình.
4. Thay khối cũ bằng khối mới, rồi mới xử lý thân.

An toàn: có điểm tin cậy. Dưới ngưỡng (thiếu quốc hiệu, bố cục lạ) thì giữ khối gốc, trả cảnh báo, không thay. Không chèn khối này vào văn bản chưa có nó. Không đoán và không «sửa» tên đơn vị, viết tắt, hay cấp cơ quan chủ quản. Có nút bật/tắt và chế độ xem trước trả danh sách thay đổi mà không ghi tệp.

### Dùng chung

- Module riêng, một file một tính năng, lối vào rõ: `normalize_paragraphs(doc, config)` và `rebuild_header_block(doc, config)`.
- Mọi tham số (thụt, regex đề mục, cỡ chữ, ngưỡng tin cậy) trong một file cấu hình.
- Báo cáo JSON: việc đã áp dụng, cảnh báo, điểm tin cậy.
- Lỗi nói rõ. Không làm hỏng tệp gốc (làm trên bản sao).
- Thêm endpoint hoặc một lựa chọn trên luồng cũ. Không phá API cũ. Chỉ thêm field tùy chọn.
- Sau khi chuẩn hóa, một bước LibreOffice headless ra PDF để xem cách hiển thị có đều không.
- Test tối thiểu: thụt bằng tab, thụt bằng dấu cách, khối quốc hiệu hỏng, văn bản không có quốc hiệu, đề mục lẫn trong thân.

Dòng cuối của yêu cầu: plan phải nói file nào đổi, file nào mới, và chỗ còn chưa rõ.

## Đã chốt

### (a) LibreOffice — container riêng

Khánh chọn container riêng trong Compose, không cài vào image backend. Các phương án bị loại: cài vào image backend, chỉ chạy trên CI, bỏ hẳn bước PDF.

- Service Compose tên `converter`. Dockerfile `docker/converter/Dockerfile`, gốc `debian:bookworm-slim`, cài `libreoffice-writer` không GUI và Python của hệ thống. Không dùng image Gotenberg.
- Ước lượng kích thước, chưa build trong repo: image giải nén khoảng 700 MB–1,1 GB; lớp nén trên registry thường khoảng 250–450 MB. Phần lớn là gói Writer và phụ thuộc, không phải script HTTP.
- Nghe trong mạng Compose tại `http://converter:8090`. Không có khóa `ports`. Không xuất cổng host. Cổng 8090 chỉ trong mạng, không chiếm 8080 của quanluong-app. Nếu sau này thật sự cần cổng host thì từ 4102 trở lên. Mặc định của plan này: không có cổng host.
- Mạng `convert` với `internal: true`. Chỉ `converter` và `backend` nối vào. `converter` không có mạng khác, nên không có lối ra internet khi chạy. `backend` vẫn ở mạng mặc định để giữ cổng 4100/4101 (hoặc 3000/8000 theo env hiện tại).
- Backend gọi HTTP nội bộ, biến `CONVERTER_URL`. Ngoài Compose biến này để trống: client không mở kết nối, PDF được bỏ qua. Timeout nối 2 giây, đọc 45 giây. Trần thân yêu cầu 15 MiB, cùng `MAX_UPLOAD_BYTES`. Mỗi request một thư mục tạm, xóa trong `finally`. Process trong image chạy user không phải root, uid 10001. `soffice` bị cắt sau 40 giây.
- Container tắt hoặc timeout: chuẩn hóa vẫn trả docx và JSON, `pdf_check.status` là `skipped`, cảnh báo ngắn «Chưa kiểm tra PDF.». Không trả 500 vì converter.
- Pytest của backend không cài LibreOffice và không gọi `soffice`. CI image converter là job riêng, lọc theo đường dẫn, không chặn job pytest.

Bước PDF này không thay việc chia trang. Xem trước vẫn dùng `w:lastRenderedPageBreak` và `w:br w:type="page"`. PDF chỉ là kiểm tra chuyển được file sau khi chuẩn hóa: HTTP 200, thân bắt đầu bằng `%PDF`, kích thước lớn hơn 0. Không lưu PDF, không trả PDF cho trình duyệt, không tuyên bố PDF khớp Word.

### (b) Thụt dòng đầu theo pack

Bỏ mặc định chung 1,27 cm và khoảng cấu hình 1–1,27 cm tách khỏi pack.

`format_config` đọc `first_line_indent_mm_default` của `DocumentStandard` đang chọn. Fixer hiện đã dùng đúng trường đó: NĐ 30 và TT 68 đều đích 12,7 mm trong khoảng 10–12,7 mm. Endpoint mới không nhận số mm từ client.

Pack cho một khoảng thì đặt đúng giá trị đích mà fixer của pack đó đã dùng. QĐ 207 chưa có module. Khi pack đó được viết (ngoài plan này), ba trường Khánh đã chốt ngày 2026-12-07 trong `docs/specs/2026-12-07-the-thuc-mo-rong.md` vẫn là: nhận cả hai nguồn, sửa về giá trị Phụ lục III. Plan này không chép các số đó vào engine.

`left_indent` của đoạn thân và của đề mục đặt 0. Không sửa độ dài tab (`w:tabs` giữ nguyên).

### (c) Cỡ chữ theo pack

Bỏ khoảng chung 12–14.

Mọi cỡ mà tính năng này ghi đều đọc từ pack của `standard_id`, lúc chạy, không khai báo lại bằng số trong `backend/app/engine/`:

| Chỗ ghi | `nd30_2020` | `bqp_tt68_2023` |
|---|---|---|
| Quốc hiệu | `national_name_format.size_pt_default` | `TT68_RULES.national_name.size_pt` |
| Tiêu ngữ | `national_motto_format.size_pt_default` | `TT68_RULES.national_motto.size_pt` |
| Cơ quan chủ quản | Pack chưa có trường. Không thêm số, không bịa điều khoản. Giữ cỡ đang có trên run. | `TT68_RULES.supervising_agency.size_pt` |
| Tên đơn vị | Cùng cách với cơ quan chủ quản. | `TT68_RULES.issuing_agency.size_pt` |
| Thân | Tính năng này không đổi cỡ thân. `/api/fix` hiện đã đặt `body_size_pt_default` khi người dùng chọn `font_size`. | Như cột trái. |
| Đề mục Điều/Chương | Không pack nào đang có trường cỡ đề mục. Không lấy cỡ trích yếu, không lấy cỡ thân, không lấy 12–14. Giữ cỡ trên run. Tên style và giãn cách chờ (e). | Như cột trái. |

QĐ 207 và QĐ 399 + HD 05 chưa có file trong `backend/app/standards/`. Khi có, chúng là `DocumentStandard` trong registry; config đọc cùng các trường. Văn bản Đảng theo spec thể thức hiện có không mang quốc hiệu. Tính năng 2 không chèn quốc hiệu vào văn bản không có sẵn câu đó.

Phông đọc `standard.font_name`. Hai câu quốc hiệu và tiêu ngữ khi dựng lại lấy chuỗi sẵn của pack (`national_motto_top` / `national_motto_sub`, hoặc `.text` trên `TT68_RULES`). Không gõ lại chuỗi trong module mới. Tên cơ quan chủ quản giữ nguyên chữ. Tên đơn vị đưa về chữ hoa đúng câu spec. Không sửa chính tả, không suy cấp cơ quan.

Đậm: chủ quản không đậm, đơn vị đậm, quốc hiệu đậm, tiêu ngữ đậm. Khớp cờ `bold` của TT 68 ở bốn chỗ đó. NĐ 30 đã có cờ đậm cho quốc hiệu và tiêu ngữ.

Gạch dưới quốc hiệu / đơn vị là `w:pBdr` cạnh dưới của đoạn, hoặc một nét vẽ, không phải `w:u` trên run. TT 68 có khoảng tỷ lệ (`issuing_agency.underline` 1/3–1/2, `national_motto.underline` đủ dòng) và fixer hiện chưa chọn một đầu của khoảng. Engine không hard-code 1/3 hay 1/2. Viền dưới bám dòng chữ trong ô vì bảng không đặt chiều rộng cột bằng milimét. Khi pack có một số đích, đọc số đó.

## Ánh xạ: dùng lại hay viết mới

Dùng lại, không viết bản thứ hai:

- Bản sao trong bộ nhớ và trần 15 MiB, câu lỗi 400/413 của `main.py`.
- `get_standard` / `STANDARDS_REGISTRY`.
- `classify_paragraphs` để biết đoạn nào là thân, chữ ký, nơi nhận. Không gán thêm vai.
- `component_ids_in_text` và `DATE_PATTERN` để thấy số/ký hiệu và ngày đang nằm trong vùng quét.
- Chuỗi và cỡ của pack, như bảng trên.
- `fix_docx_bytes` giữ nguyên cho `/api/fix`. Endpoint mới không gọi nó, vì nó còn đổi chữ khi `national_motto`, `date_format`, `extra_whitespace` được chọn.
- Luật cấm chia trang bằng LibreOffice cho ô xem trước.

Viết mới, vì chưa có:

- Xóa tab/dấu cách đầu đoạn rồi mới đặt thụt. Fixer hiện chỉ đặt thụt.
- Nhận đề mục bằng outline hoặc regex. Analyzer không làm việc này.
- Khớp gạch `–` `—` của tiêu ngữ. `_phrase_role` không đổi, để luật phân tích cũ giữ hành vi.
- Dựng bảng hai cột không viền.
- Điểm tin cậy, xem trước, báo cáo JSON, client PDF.

Không nhân bản: bảng mm/pt thứ hai, bộ nhận vai thứ hai, LibreOffice trong image backend, id quy chuẩn mới, nhãn Thông tư 183.

`_phrase_role` và bốn heuristic PR #6 nằm yên trong `roles.py`. Module dựng khối đọc chữ và cờ đậm, không ghi ngược vai `issuing_agency`.

Chữ thuần: `plain_paragraphs(text) -> list[str]` tách theo `\n` (một `\r\n` là một ranh giới). Hàm này có test và chưa nối vào `POST /api/analyze`. Dán chữ là việc của spec thể thức khác.

## Hợp đồng API

`POST /api/analyze` và `POST /api/fix` không thêm field bắt buộc, không đổi kiểu trả về.

Endpoint mới `POST /api/normalize`, chỉ thêm lựa chọn:

| Field | Bắt buộc | Mặc định | Ý nghĩa |
|---|---|---|---|
| `file` | có | | `.docx`, cùng `_validate_docx` |
| `standard_id` | không | `nd30_2020` | Chọn pack, cùng `get_standard` |
| `rebuild_header` | không | `false` | Tắt thì không đụng khối quốc hiệu |
| `dry_run` | không | `false` | Có thì trả danh sách thay đổi, `docx_base64` null, không gọi PDF |

Không nhận `indent_mm` hay `font_size` từ client.

Luồng: đọc bytes vào `BytesIO`, không ghi tệp tải lên. Nếu `rebuild_header` thì gọi `rebuild_header_block`, rồi luôn gọi `normalize_paragraphs`. `dry_run` thì hủy bản sao sau khi có danh sách. Ngược lại thì lưu bytes mới, mã hóa base64 vào JSON, rồi gọi kiểm tra PDF. PDF lỗi không làm mất docx.

Lỗi tệp dùng lại câu hiện có: «Chỉ hỗ trợ file định dạng .docx.», «File tải lên đang trống.», «File vượt quá giới hạn 15 MB.», «Không tìm thấy bộ quy chuẩn: …», «Không đọc được file .docx. Vui lòng kiểm tra file có bị hỏng không.», «Không xử lý được file .docx.» Không trả nội dung exception ra client. Không log chữ văn bản, tên cơ quan đã tách, hay bytes.

## Báo cáo JSON

Một model Pydantic, trả về từ endpoint mới.

- `dry_run`: bool
- `standard_id`: str
- `applied`: danh sách `{kind, paragraph_index, detail}`. `kind` là `indent`, `heading`, `header_block`, `tab_kept`. `detail` là mã ngắn (`leading_tab_removed`, `first_line_indent`, `soft_break_kept`, `header_rebuilt`, `tab_kept`). Không nhét nguyên câu đoạn vào `detail`.
- `warnings`: danh sách câu ngắn. Tab giữa dòng dùng đúng «cần kiểm tra thủ công» (một lần là đủ). Khối không được thay khi đã bật dựng lại: «Giữ nguyên khối quốc hiệu.» PDF không chạy hoặc hỏng, và không phải xem trước: «Chưa kiểm tra PDF.»
- `confidence`: số 0 đến 1, hoặc null khi không bật dựng lại.
- `header_rebuilt`: bool
- `extracted`: `supervising_agency`, `unit_name`, `symbol`, `place_and_date`, mỗi cái là chuỗi hoặc null. Có mặt để xem trước nhìn thấy chữ đã tách. Vị trí số/ký hiệu và địa danh/ngày trong bảng chờ (d): khi chưa chọn, các dòng đó không bị xóa và không bị đưa vào bảng; nếu chúng nằm trong vùng khối thì không thay khối.
- `pdf_check`: `{status, warning}` với `status` là `ok`, `skipped`, hoặc `failed`.
- `docx_base64`: chuỗi khi đã ghi bản sao ra bytes; null khi `dry_run`.

Ngưỡng công cụ mặc định 0,8 và cửa sổ 8 đoạn đầu cộng bảng đầu tiên nằm trong file cấu hình, ghi rõ không phải điều luật. Chỉ mức 1,0 qua ngưỡng. Thiếu một trong hai câu, hai câu không cùng một dải đoạn hoặc cùng một bảng, dải đó chứa vai `body`, chứa số/ký hiệu hoặc ngày, chứa ảnh, hoặc không tách được đúng một dòng đậm và một dòng không đậm cho hai dòng trái: điểm dưới ngưỡng, giữ nguyên khối.

## Cấu hình

Một file `backend/app/engine/format_config.py`.

`FormatConfig` giữ `standard_id`, đích thụt đã đọc, cỡ đã đọc (nullable chỗ pack chưa có trường), regex đề mục đã biên dịch, ngưỡng, bề rộng cửa sổ, cờ `rebuild_header`. Hàm `load_format_config(standard, *, rebuild_header) -> FormatConfig` là chỗ duy nhất đọc pack.

Regex khởi đầu là ví dụ trong spec: `^(Điều\s+\d+|Chương\s+[IVX]+|[IVX]+\.|\d+\.)`. Đây là mặc định công cụ, sửa trong file cấu hình, không phải câu trích điều luật.

Tên style đề mục và các giá trị giãn cách để trống đến khi (e) có đáp. Task triển khai không điền số.

## Kiểm thử

Pytest trong `backend/tests/`, tài liệu giả bằng python-docx, câu do dự án viết.

Bắt buộc:

- Đoạn thân mở đầu bằng tab: hết ký tự tab, `first_line_indent` bằng đích của pack đang chọn, `left_indent` 0, phần chữ sau tab giữ nguyên, `w:tabs` không đổi.
- Đoạn thân mở đầu bằng dấu cách: cùng khẳng định.
- Khối có hai câu nhưng bố cục lạ: không có bảng mới, chữ cũ còn, cảnh báo «Giữ nguyên khối quốc hiệu.», `confidence` dưới ngưỡng.
- Tệp không có hai câu: số đoạn và số bảng không tăng.
- Một đề mục đúng regex đứng giữa hai đoạn thân: đề mục không có thụt dòng đầu; hai đoạn thân vẫn thụt theo pack.

Thêm để khóa các chỗ dễ vỡ: ngắt mềm vẫn trong cùng `w:p`; `\n` trên chữ thuần tách đoạn; tab giữa dòng còn và có đúng câu cảnh báo; danh sách có `numPr` không bị đổi thụt; ô bảng, đầu trang, chân trang không đổi chữ; tên đơn vị không bị viết lại ngoài việc hoa chữ; cỡ TT 68 và NĐ 30 lấy từ object pack; `dry_run` không có `docx_base64`; `/api/fix` vẫn trả docx; converter lỗi thì JSON vẫn có docx và «Chưa kiểm tra PDF.»; pytest không cần image LibreOffice.

`test_roles.py` và `test_open_points_stay_unspecified` phải còn xanh mà không sửa các file đó.

## Ranh giới

Luôn: làm trên bản sao; tham số pháp lý đọc từ pack; test trích qua thuộc tính pack; một việc một commit ở PR triển khai sau; tiếng Anh trong commit, tiếng Việt trong PR.

Hỏi trước: thêm số có trích dẫn vào `nd30_2020.py` cho cỡ cơ quan; đặt tên style đề mục; đặt số/ký hiệu vào bảng; xuất cổng host cho converter; thêm thư viện.

Không: sửa `roles.py` cho bốn heuristic PR #6; điền ba `open_points` của TT 68; đổi id `bqp_tt68_2023`; gọi bộ này là Thông tư 183; hard-code mm/pt trong engine; gọi `fix_docx_bytes` từ endpoint mới; cài LibreOffice vào `backend/Dockerfile`; log chữ người dùng; ghi tệp tải lên; chèn quốc hiệu khi văn bản chưa có; sửa chữ ngoài việc xóa khoảng trắng đầu đoạn, hoa tên đơn vị, và thay hai câu đầu bằng đúng chuỗi của pack.

## Ngoài phạm vi

- Sửa `frontend/` (câu f, PR sau).
- Viết module QĐ 207, QĐ 399, HD 05.
- Dán chữ vào `/api/analyze`, PDF đầu vào, chính tả.
- Đổi cách chia trang của ô xem trước.
- PR #18 và nhánh `cursor/workspace-scroll-02c9`.

## Câu hỏi còn mở

### (d) Số/ký hiệu và địa danh/ngày trong bảng mới

Spec bảo tách chúng nếu có, trong khi bố cục chỉ liệt kê bốn dòng. Chưa chọn. Đến lúc chọn, triển khai không đưa chúng vào bảng và không xóa chúng. Vùng khối có chứa chúng thì coi là dưới ngưỡng, giữ khối gốc.

1. Cột trái thêm số/ký hiệu dưới gạch tên đơn vị; cột phải thêm địa danh/ngày dưới tiêu ngữ.
2. Hai dòng đó đứng ngay dưới bảng, nguyên câu, không nằm trong ô.
3. Giữ cách an toàn hiện mô tả: có chúng trong vùng quét thì không dựng lại.

### (e) Style đề mục và giãn cách

Chưa có tên style, `space_before`, `space_after`, hay một trường cỡ đề mục trong pack. Không bịa điều khoản. Phần đã làm được không phụ thuộc câu này: nhận đề mục, bỏ thụt dòng đầu, không đổi cỡ.

Cần Khánh chọn: tên style Word, có tạo style mới hay chỉ sửa đoạn, và các giá trị giãn cách (kèm chỗ trích nếu lấy từ văn bản luật). Cỡ đề mục chỉ xuất hiện khi một pack có trường đã trích.

### (f) Chỗ đặt nút và xem trước

PR giao diện sau. Không sửa frontend trong đợt backend. Desktop trước, chữ Việt, không có đoạn văn giải thích, frontend không tính điểm tin cậy và không đọc cấu trúc docx, không đổi `/api/fix`.

Ba chỗ, chưa chọn:

1. Thẻ «Bước 2 · Chuẩn hóa» trong `frontend/src/components/step-column.tsx`, dưới nút «Chuẩn hóa thể thức»: hai hộp «Dựng lại quốc hiệu» và «Xem trước». Cảnh báo chỉ hiện khi JSON có `warnings`, bằng kiểu chữ cảnh báo sẵn có.
2. Hai dòng trong `<details>` «Sửa N nhóm». Nhóm này đang gửi luật của `/api/fix`, khác endpoint mới.
3. «Xem trước» không tạo nút tải. Kết quả ngồi ở khối «Kết quả rà soát» của cùng thẻ. Tải file chỉ sau lần chạy không phải xem trước.

Select quy chuẩn giữ ở Bước 1, `name="standard_id"`. `handleViewFixed` trong `frontend/src/app/page.tsx` vẫn gọi `/api/fix` rồi `/api/analyze`. Luồng mới là hàm khác.

Chữ trên giao diện, khi làm PR đó, chỉ các nhãn ngắn ở trên cộng câu cảnh báo do API trả.

## File

PR tài liệu này chỉ thêm hai file markdown.

PR triển khai sau, khi Khánh duyệt plan:

Thêm: `backend/app/engine/format_config.py`, `format_report.py`, `normalize_paragraphs.py`, `rebuild_header_block.py`, `pdf_check.py`; `backend/tests/test_format_config.py`, `test_format_report.py`, `test_normalize_paragraphs.py`, `test_rebuild_header_block.py`, `test_normalize_api.py`, `test_pdf_check.py`; `docker/converter/Dockerfile`, `docker/converter/server.py`.

Sửa: `backend/app/main.py`, `docker-compose.yml`, `.env.example`, `.github/workflows/ci.yml`.

Không sửa: `fixer.py`, `roles.py`, `analyzer.py`, `nd30_2020.py`, `bqp.py`, `backend/Dockerfile`, `frontend/`.

## Tiêu chí xong của bản triển khai

- Đúng các mục đã chốt và phần spec không bị (a)(b)(c) thay.
- (d)(e)(f) chưa chọn thì không bịa vị trí số/ngày, không bịa style, không sửa UI.
- Pytest backend xanh mà không có LibreOffice trong image pytest.
- `POST /api/fix` vẫn trả docx khi không gửi field mới, vì endpoint cũ không có field mới.
- Không có `.env`, token, hay câu văn bản thật trong commit.
