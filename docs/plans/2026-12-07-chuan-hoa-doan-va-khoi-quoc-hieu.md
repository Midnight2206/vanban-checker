# Chuẩn hóa đoạn và dựng lại khối quốc hiệu — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Thêm một endpoint tùy chọn chuẩn hóa đoạn và, khi được bật, dựng lại khối quốc hiệu trên bản sao của `.docx`, kèm báo cáo JSON và bước PDF ở container riêng.

**Architecture:** Hai hàm mới nhận `Document` và `FormatConfig`. Config đọc pack hiện có theo `standard_id`. `POST /api/normalize` là lối vào mới. `POST /api/analyze` và `POST /api/fix` giữ nguyên. PDF là HTTP nội bộ tới service `converter`; converter tắt thì docx và JSON vẫn trả về.

**Tech Stack:** Python, FastAPI, Pydantic, python-docx, pytest. Docker Compose. Image converter: `debian:bookworm-slim` + LibreOffice Writer, không GUI.

**Spec:** `docs/specs/2026-12-07-chuan-hoa-doan-va-khoi-quoc-hieu.md`

PR tài liệu không thực hiện các task dưới. Không merge. Không đụng PR #18.

## Global Constraints

- Fixer không đổi câu chữ của thân. Xóa tab hoặc dấu cách chỉ ở đầu đoạn thân. Hoa chữ chỉ trên tên đơn vị khi khối được dựng lại. Hai câu quốc hiệu và tiêu ngữ lấy chuỗi có sẵn của pack.
- Thông số thể thức nằm trong `backend/app/standards/`, có trích dẫn. Engine không khai báo 10, 12.7, 13, 14 hay 1,27 làm nguồn số. Đọc thuộc tính pack lúc chạy.
- Id quân sự là `bqp_tt68_2023`. Không đổi tên, không gắn nhãn Thông tư 183.
- Bốn heuristic PR #6 trong `roles.py` giữ nguyên. Ba `open_points` trong `bqp.py` giữ nguyên.
- Làm trên `BytesIO`. Không ghi tệp tải lên. Không log chữ văn bản.
- Chỉ thêm field tùy chọn trên endpoint mới. Không thêm field vào `/api/analyze` hay `/api/fix`.
- LibreOffice chỉ trong service `converter`. Không có khóa `ports`. Mạng `convert` là `internal: true`.
- Trên Mac, 8000/3000/8080 thuộc quanluong-app; vanban-checker dùng 4100/4101 qua env. Plan không đổi mặc định 3000/8000 của repo và không mở cổng host mới.
- (d)(e)(f) chưa chọn thì không triển khai phần đó.
- Commit triển khai: tiếng Anh, một ý một commit, nhánh `feat/…` hoặc `fix/…` sau, không commit lên nhánh tài liệu này.

## Review Focus

Năm tình huống spec không giao cho một test có tên sẵn, gắn vào task ghi bên:

- Tab giữa dòng chữ ký bị xóa. Kỳ vọng ký tự tab còn và warnings có «cần kiểm tra thủ công». Test ở task 3.
- Đề mục «Điều 1» nằm giữa thân bị thụt như đoạn thân. Kỳ vọng đề mục hết thụt dòng đầu, hai đoạn kề vẫn thụt theo pack. Test ở task 3.
- Văn bản không có quốc hiệu bị thêm bảng. Kỳ vọng số bảng không tăng. Test ở task 4.
- Converter tắt làm endpoint trả 500 hoặc mất docx. Kỳ vọng JSON có `docx_base64` và cảnh báo «Chưa kiểm tra PDF.». Test ở task 6.
- Luồng mới đổi vai «Kính gửi» hoặc viết lại câu thân. Kỳ vọng `roles.py` không đổi và `paragraph.text` sau phần tab đầu giữ nguyên. Khóa bằng test task 3 cộng pytest `test_roles.py` sẵn có.

## File

Thêm:

- `backend/app/engine/format_config.py`
- `backend/app/engine/format_report.py`
- `backend/app/engine/normalize_paragraphs.py`
- `backend/app/engine/rebuild_header_block.py`
- `backend/app/engine/pdf_check.py`
- `backend/tests/test_format_config.py`
- `backend/tests/test_format_report.py`
- `backend/tests/test_normalize_paragraphs.py`
- `backend/tests/test_rebuild_header_block.py`
- `backend/tests/test_normalize_api.py`
- `backend/tests/test_pdf_check.py`
- `docker/converter/Dockerfile`
- `docker/converter/server.py`

Sửa:

- `backend/app/main.py`
- `docker-compose.yml`
- `.env.example`
- `.github/workflows/ci.yml`

Không sửa: `backend/app/engine/fixer.py`, `roles.py`, `analyzer.py`, `backend/app/standards/nd30_2020.py`, `bqp.py`, `backend/Dockerfile`, mọi file `frontend/`.

Dùng lại: `get_standard`, `classify_paragraphs`, `component_ids_in_text`, `DATE_PATTERN`, `DocumentStandard`, `TT68_RULES`, `_validate_docx`, `MAX_UPLOAD_BYTES`, `fix_docx_bytes` chỉ để chứng minh `/api/fix` không đổi.

Viết mới vì chưa có: xóa khoảng trắng đầu đoạn, nhận đề mục, khớp gạch dài của tiêu ngữ, bảng không viền, điểm tin cậy, JSON, client PDF. Không copy bảng mm/pt. Không sửa `_phrase_role`.

## Task 1: FormatConfig đọc pack

**Files:**

- Tạo: `backend/app/engine/format_config.py`
- Tạo: `backend/tests/test_format_config.py`
- Không sửa: `nd30_2020.py`, `bqp.py`

**Interfaces:**

- Consumes: `DocumentStandard`, `get_standard`, `TT68_RULES`.
- Produces: `load_format_config(standard: DocumentStandard, *, rebuild_header: bool) -> FormatConfig`.
  - `FormatConfig.indent_mm` bằng `standard.first_line_indent_mm_default`
  - `FormatConfig.body_size_pt` bằng `standard.body_size_pt_default` (đọc để có mặt, task 3 không ghi cỡ thân)
  - `FormatConfig.national_name_pt`, `national_motto_pt` lấy theo bảng trong spec
  - `FormatConfig.supervising_pt`, `unit_pt` là `float | None` (None với `nd30_2020`)
  - `FormatConfig.font_name` bằng `standard.font_name`
  - `FormatConfig.heading_regex` biên dịch ví dụ trong spec
  - `FormatConfig.confidence_threshold` là 0.8, `header_scan_paragraphs` là 8, comment trong file nói rõ đây là ngưỡng công cụ
  - `FormatConfig.rebuild_header: bool`
  - `FormatConfig.motto_top` và `motto_sub` là chuỗi của pack, không phải literal mới

- [ ] **Step 1: Viết test đỏ**

Trong `test_format_config.py`: với `get_standard("nd30_2020")` và `get_standard("bqp_tt68_2023")`, `indent_mm` bằng `first_line_indent_mm_default` của chính object đó; cỡ quốc hiệu và tiêu ngữ bằng trường pack tương ứng; `supervising_pt` và `unit_pt` của NĐ 30 là None, của TT 68 bằng `TT68_RULES.supervising_agency.size_pt` và `issuing_agency.size_pt`. Source của `format_config.py` không chứa các token `12.7`, `13`, `14` (đọc file bằng test, bỏ qua comment).

- [ ] **Step 2: Chạy test, thấy đỏ**

Run: `cd backend && python3 -m pytest tests/test_format_config.py -q`

Kỳ vọng: FAIL vì chưa có module.

- [ ] **Step 3: Viết `load_format_config`**

Đọc thuộc tính. Nhánh `standard.id == "bqp_tt68_2023"` đọc `TT68_RULES` cho bốn cỡ đầu trang. Nhánh còn lại đọc `ComponentFormat` trên standard cho quốc hiệu và tiêu ngữ, để `supervising_pt` và `unit_pt` là None khi standard không có trường đó. Không thêm trường vào `DocumentStandard`.

- [ ] **Step 4: Chạy test, thấy xanh**

Run: `cd backend && python3 -m pytest tests/test_format_config.py -q`

Kỳ vọng: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/engine/format_config.py backend/tests/test_format_config.py
git commit -m "feat: read format targets from the selected rule pack"
```

## Task 2: Model báo cáo

**Files:**

- Tạo: `backend/app/engine/format_report.py`
- Tạo: `backend/tests/test_format_report.py`

**Interfaces:**

- Produces: các model Pydantic `AppliedChange`, `PdfCheck`, `ExtractedHeader`, `FormatReport` đúng field trong spec, mục Báo cáo JSON.
- `AppliedChange.kind` là `indent | heading | header_block | tab_kept`.
- `PdfCheck.status` là `ok | skipped | failed`.

- [ ] **Step 1: Viết test đỏ**

`FormatReport` dựng được với `dry_run` true, `docx_base64` None, `pdf_check.status` `skipped`. Field ngoài spec làm test fail khi có thêm.

- [ ] **Step 2: Chạy test, thấy đỏ**

Run: `cd backend && python3 -m pytest tests/test_format_report.py -q`

Kỳ vọng: FAIL vì chưa có model.

- [ ] **Step 3: Khai báo model**

Không thêm field ngoài spec. `docx_base64` mặc định None.

- [ ] **Step 4: Chạy test, thấy xanh**

Run: `cd backend && python3 -m pytest tests/test_format_report.py -q`

- [ ] **Step 5: Commit**

```bash
git add backend/app/engine/format_report.py backend/tests/test_format_report.py
git commit -m "feat: add the normalization report model"
```

## Task 3: `normalize_paragraphs`

**Files:**

- Tạo: `backend/app/engine/normalize_paragraphs.py`
- Tạo: `backend/tests/test_normalize_paragraphs.py`
- Không sửa: `fixer.py`, `roles.py`

**Interfaces:**

- Consumes: `FormatConfig`, `classify_paragraphs`.
- Produces:
  - `plain_paragraphs(text: str) -> list[str]`
  - `normalize_paragraphs(doc, config: FormatConfig) -> list[AppliedChange]`
  - Hàm phụ `is_heading(paragraph, config) -> bool` trong cùng file: đúng nếu đoạn hoặc style của nó có `outlineLvl`, hoặc `heading_regex` khớp `paragraph.text` đã strip. Không có danh sách tên style tiếng Việt.

- [ ] **Step 1: Viết test đỏ**

Dựng docx giả, pack `nd30_2020` và một lần với `bqp_tt68_2023`.

- `test_leading_tab_becomes_pack_indent`: thân bắt đầu bằng tab; sau gọi hàm, chữ sau tab còn nguyên, không còn ký tự tab đầu, `first_line_indent` bằng `config.indent_mm`, `left_indent` bằng 0, phần tử `w:tabs` còn.
- `test_leading_spaces_become_pack_indent`: cùng vậy với dấu cách.
- `test_soft_break_stays_in_the_paragraph`: một `w:br` không có `w:type` hoặc type `text` vẫn là con của cùng `w:p`; số `w:p` không tăng.
- `test_plain_newline_splits_paragraphs`: `plain_paragraphs("một\nhai")` dài 2; `plain_paragraphs("một\r\nhai")` dài 2.
- `test_mid_line_tab_is_kept`: đoạn chữ ký có tab sau chữ; tab còn; danh sách change có `kind="tab_kept"`.
- `test_heading_between_body_has_no_first_line_indent`: đoạn «Điều 1. …» giữa hai thân; đề mục không thụt dòng đầu; hai thân thụt theo pack; cỡ chữ của đề mục không đổi.
- `test_outline_heading_has_no_first_line_indent`: đoạn có `outlineLvl`, chữ không khớp regex; không thụt dòng đầu.
- `test_numbered_list_is_unchanged`: đoạn có `numPr` giữ nguyên thụt và chữ.
- `test_table_header_footer_text_unchanged`: chữ ô bảng, header, footer bằng lúc trước.

Cảnh báo «cần kiểm tra thủ công» do task 5 ghép từ `tab_kept`. Task 3 trả change, chưa dựng câu.

- [ ] **Step 2: Chạy test, thấy đỏ**

Run: `cd backend && python3 -m pytest tests/test_normalize_paragraphs.py -q`

Kỳ vọng: FAIL vì chưa có hàm.

- [ ] **Step 3: Hiện thực tối thiểu**

Chỉ đi `doc.paragraphs`. Vai `body` từ `classify_paragraphs`, không phải đề mục, không có `numPr`: xóa tab và dấu cách ở đầu (trước ký tự không trắng đầu tiên), đặt thụt và `left_indent` 0. Đề mục: thụt dòng đầu bỏ, `left_indent` 0, không đặt style, không đặt spacing, không đặt cỡ. Tab sau ký tự không trắng: để nguyên, thêm `tab_kept`. Không sửa run chữ ngoài khoảng trắng đầu. Không vào header, footer, ô bảng.

- [ ] **Step 4: Chạy test, thấy xanh**

Run: `cd backend && python3 -m pytest tests/test_normalize_paragraphs.py tests/test_roles.py -q`

Kỳ vọng: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/engine/normalize_paragraphs.py backend/tests/test_normalize_paragraphs.py
git commit -m "feat: normalize body indent without rewriting the words"
```

**Task 3b, chưa làm:** khi (e) có tên style và số giãn cách đã trích, một task sau mới gán style chung. Không tạo style trong đợt này.

## Task 4: `rebuild_header_block`

**Files:**

- Tạo: `backend/app/engine/rebuild_header_block.py`
- Tạo: `backend/tests/test_rebuild_header_block.py`
- Không sửa: `roles.py`, `analyzer.py`, `bqp.py`, `nd30_2020.py`

**Interfaces:**

- Consumes: `FormatConfig`, `classify_paragraphs`, `component_ids_in_text`, `DATE_PATTERN`, model `ExtractedHeader` và `AppliedChange`.
- Produces: `rebuild_header_block(doc, config) -> HeaderRebuild`. `HeaderRebuild` có `confidence: float`, `rebuilt: bool`, `changes: list[AppliedChange]`, `extracted: ExtractedHeader`, `warning: str | None`.
- So khớp gần nằm trong file này: casefold, gộp khoảng trắng, đổi `–` và `—` thành `-`, rồi tìm `motto_top` và `motto_sub` đã fold. Không gọi `_phrase_role`.

- [ ] **Step 1: Viết test đỏ**

- `test_malformed_block_is_kept`: hai câu cách nhau bởi một đoạn thân dài; không thêm bảng; chữ cũ còn; `rebuilt` false; `confidence` < 0.8; warning «Giữ nguyên khối quốc hiệu.»
- `test_document_without_quoc_hieu_gains_no_table`: công văn giả không có hai câu; số bảng và số đoạn không tăng; warning cùng câu trên.
- `test_symbol_or_date_inside_block_blocks_rebuild`: vùng đầu có đủ hai câu, hai dòng cơ quan, và một dòng số theo `document_symbol_prefix`; `rebuilt` false; dòng số còn nguyên văn. Đây là hành vi cho đến khi (d) được chọn.
- `test_four_line_block_becomes_borderless_table`: đúng bốn đoạn (chủ quản không đậm, đơn vị đậm, quốc hiệu, tiêu ngữ), không số, không ngày, không ảnh. Sau gọi: một bảng hai cột, không viền (`tblBorders` nil), không có `w:u` trên run, tên chủ quản đúng từng ký tự, tên đơn vị là bản hoa của chữ cũ, quốc hiệu và tiêu ngữ bằng chuỗi pack, cỡ quốc hiệu bằng `config.national_name_pt`.
- `test_fuzzy_dashes_match`: tiêu ngữ dùng `–` hoặc `—` vẫn nhận được ở fixture bốn dòng.
- `test_tt68_unit_size_comes_from_rules`: cùng fixture với `bqp_tt68_2023`, cỡ đơn vị bằng `config.unit_pt`, không phải số ghi trong test ngoài cách so với config.
- `test_nd30_agency_size_unchanged`: với `nd30_2020`, run cơ quan chủ quản giữ cỡ đã đặt trên fixture.

- [ ] **Step 2: Chạy test, thấy đỏ**

Run: `cd backend && python3 -m pytest tests/test_rebuild_header_block.py -q`

Kỳ vọng: FAIL.

- [ ] **Step 3: Hiện thực tối thiểu**

Cửa sổ: `header_scan_paragraphs` đoạn đầu của `doc.paragraphs` và `doc.tables[0]` nếu có. Cả hai câu phải nằm trong một dải đoạn liền nhau hoặc trong bảng đầu. Dải có vai `body`, có `document_symbol` theo `component_ids_in_text`, có ngày mà `DATE_PATTERN` khớp và phần đuôi chỉ là dấu câu, hoặc có `w:drawing` / `w:pict`: `confidence` 0.4, không sửa. Thiếu một câu: `confidence` 0, không thêm bảng. Đủ điều kiện và đúng một dòng đậm cộng một dòng không đậm ngoài hai câu: `confidence` 1, thay dải đó bằng bảng. Ô trái hai đoạn, ô phải hai đoạn. Cỡ và phông từ config; cỡ None thì không gọi gán size. Đậm theo spec. Viền dưới `w:pBdr` trên đoạn tên đơn vị và đoạn tiêu ngữ. Không đặt chiều rộng cột bằng mm. Không ghi vai mới.

- [ ] **Step 4: Chạy test, thấy xanh**

Run: `cd backend && python3 -m pytest tests/test_rebuild_header_block.py tests/test_roles.py tests/test_tt68_bqp.py::test_open_points_stay_unspecified -q`

Kỳ vọng: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/engine/rebuild_header_block.py backend/tests/test_rebuild_header_block.py
git commit -m "feat: rebuild a confident header block without guessing names"
```

**Chưa làm, chờ (d):** đưa `extracted.symbol` và `extracted.place_and_date` vào ô bảng hoặc xuống dưới bảng. Field extracted vẫn điền khi nhận ra, kể cả lúc không dựng lại, để xem trước thấy chữ.

## Task 5: `POST /api/normalize`

**Files:**

- Sửa: `backend/app/main.py`
- Tạo: `backend/tests/test_normalize_api.py`
- Dùng model task 2. Nếu task 2 chưa commit, gộp vào commit này.

**Interfaces:**

- Consumes: `load_format_config`, `normalize_paragraphs`, `rebuild_header_block`, `FormatReport`, `_validate_docx`, `get_standard`.
- Produces: `POST /api/normalize`. Form `file`, `standard_id` mặc định `nd30_2020`, `rebuild_header` mặc định false, `dry_run` mặc định false. Trả `FormatReport`.
- Thứ tự trên bản sao: dựng khối chỉ khi cờ bật, rồi `normalize_paragraphs`. `dry_run` thì `docx_base64` None và `pdf_check.status` `skipped`, warning PDF null. Ngược lại base64 của bytes đã save. Chưa gọi converter đến task 6: `pdf_check` tạm `skipped` với warning «Chưa kiểm tra PDF.» khi không phải dry-run. Task 6 đổi thành gọi thật.

- [ ] **Step 1: Viết test đỏ**

Dùng TestClient.

- `test_dry_run_has_no_docx`: `dry_run=true`, body có `applied`, `docx_base64` null.
- `test_rebuild_off_leaves_header`: fixture bốn dòng, không gửi `rebuild_header`; không có bảng; `confidence` null; không có câu «Giữ nguyên khối quốc hiệu.»
- `test_fix_endpoint_still_returns_docx`: `POST /api/fix` cùng file trả media type docx, không phải JSON.
- `test_analyze_contract_unchanged`: `POST /api/analyze` không cần field mới và vẫn có `issues`.
- `test_tab_warning_copy`: đoạn có tab giữa dòng; `warnings` chứa đúng «cần kiểm tra thủ công» một lần.
- `test_words_survive_normalize`: câu thân sau tab bằng câu đã cho, bỏ phần tab đầu.

- [ ] **Step 2: Chạy test, thấy đỏ**

Run: `cd backend && python3 -m pytest tests/test_normalize_api.py -q`

Kỳ vọng: FAIL, 404 hoặc thiếu route.

- [ ] **Step 3: Thêm route**

Gọi `_validate_docx` trước. `get_standard` lỗi thì 400 với `str(exc)` như route cũ. `Document(...)` lỗi thì 400 «Không đọc được file .docx. Vui lòng kiểm tra file có bị hỏng không.» Lỗi khác khi sửa thì 400 «Không xử lý được file .docx.» Không đưa `exception` text vào `detail`. Không log text. `applied` là `changes` của khối (khi bật) cộng `changes` của chuẩn hóa đoạn. `warnings` ghép `HeaderRebuild.warning` và, nếu có ít nhất một `tab_kept`, đúng một câu «cần kiểm tra thủ công».

- [ ] **Step 4: Chạy pytest cả thư mục**

Run: `cd backend && python3 -m pytest -q`

Kỳ vọng: PASS, gồm test fixer và roles cũ.

- [ ] **Step 5: Commit**

```bash
git add backend/app/main.py backend/app/engine/format_report.py backend/tests/test_normalize_api.py
git commit -m "feat: add an optional normalize endpoint that keeps the old fix API"
```

## Task 6: Container converter và client PDF

**Files:**

- Tạo: `docker/converter/Dockerfile`, `docker/converter/server.py`
- Tạo: `backend/app/engine/pdf_check.py`
- Tạo: `backend/tests/test_pdf_check.py`
- Sửa: `backend/app/main.py` (thay bước PDF tạm của task 5), `docker-compose.yml`, `.env.example`
- Không sửa: `backend/Dockerfile`, `backend/requirements.txt`

**Interfaces:**

- `check_pdf(docx: bytes) -> PdfCheck`. `CONVERTER_URL` rỗng: trả `skipped`, warning «Chưa kiểm tra PDF.», không mở socket. URL có giá trị: POST bytes tới `CONVERTER_URL + "/convert"`, timeout nối 2 giây, đọc 45 giây. HTTP 200 và thân bắt đầu bằng `%PDF`: `ok`, warning null. Mọi lỗi mạng, timeout, trạng thái khác, thân không phải PDF: `skipped` hoặc `failed`, warning «Chưa kiểm tra PDF.», không ném ra route.
- `server.py` dùng thư viện chuẩn. `GET /health` trả `ok`. `POST /convert` từ chối thân lớn hơn 15 MiB bằng 413, ghi tệp tạm, chạy `soffice --headless --norestore --convert-to pdf`, xóa thư mục tạm trong `finally`, cắt process sau 40 giây. User trong image uid 10001.
- Compose: service `converter`, build `./docker/converter`, không `ports`, chỉ mạng `convert` (`internal: true`). `backend` thêm mạng `convert` và `CONVERTER_URL=http://converter:8090`. Không `depends_on` converter, để backend vẫn lên khi converter tắt.
- `.env.example`: dòng chú thích `CONVERTER_URL` để trống khi chạy uvicorn trên host; Compose ghi đè. Không thêm cổng host.

- [ ] **Step 1: Viết test đỏ cho client**

Monkeypatch URL và HTTP. Ba case: URL rỗng không gọi mạng và warning đúng câu; POST trả `%PDF` thì `ok` và warning null; `URLError` hoặc timeout thì warning đúng câu và hàm không ném. Không cài LibreOffice.

- [ ] **Step 2: Chạy test, thấy đỏ**

Run: `cd backend && python3 -m pytest tests/test_pdf_check.py -q`

- [ ] **Step 3: Viết client, nối vào route, thêm service Compose và server**

Route gọi `check_pdf` chỉ khi `dry_run` false, sau khi đã có bytes. Lỗi PDF không đổi `docx_base64`. Thêm vào `test_normalize_api.py` một case: monkeypatch `check_pdf` trả `skipped` với warning «Chưa kiểm tra PDF.»; response vẫn có `docx_base64` khác null và có câu cảnh báo đó.

- [ ] **Step 4: Pytest vẫn không cần converter**

Run: `cd backend && python3 -m pytest -q`

Kỳ vọng: PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/engine/pdf_check.py backend/tests/test_pdf_check.py backend/app/main.py docker/converter/Dockerfile docker/converter/server.py docker-compose.yml .env.example
git commit -m "feat: check normalized docx in a separate LibreOffice container"
```

## Task 7: CI không kéo LibreOffice vào pytest

**Files:**

- Sửa: `.github/workflows/ci.yml`

**Interfaces:**

- Job `backend` và `frontend` giữ nguyên, không cài `libreoffice`.
- Job mới `converter` có `paths` lọc `docker/converter/**` và `.github/workflows/ci.yml`. Build image, chạy container không xuất cổng và không gắn mạng ngoài, `docker exec` vào `127.0.0.1:8090` với một docx sinh trong job. Kỳ vọng thân trả về bắt đầu bằng `%PDF`. Job này không chạy trên PR chỉ sửa docs hoặc chỉ sửa backend.

- [ ] **Step 1: Thêm job**

Không đổi lệnh `python -m pytest -q` của job backend.

- [ ] **Step 2: Commit**

```bash
git add .github/workflows/ci.yml
git commit -m "ci: convert one fixture in the LibreOffice image only when it changes"
```

## Giao diện — chờ (f), không làm trong task 1–7

Không sửa `frontend/`. PR sau, desktop trước, không đoạn giải thích, không logic docx trên trình duyệt.

Ba chỗ chưa chọn, chi tiết trong spec mục (f): dưới nút «Chuẩn hóa thể thức» ở `frontend/src/components/step-column.tsx`; trong «Sửa N nhóm»; hoặc chỉ ở khối kết quả khi xem trước. Select quy chuẩn ở Bước 1. `handleViewFixed` trong `frontend/src/app/page.tsx` giữ `/api/fix`.

## Đối chiếu spec

| Yêu cầu | Task |
|---|---|
| Giữ `w:p`, ngắt mềm, `\n` | 3 |
| Xóa tab/dấu cách đầu, không sửa độ dài tab, `left_indent` 0 | 3 |
| Thụt và cỡ lấy từ pack | 1, 3, 4 |
| Đề mục không thụt; style chung | 3 làm phần thụt; 3b chờ (e) |
| Tab giữa dòng, đúng câu cảnh báo | 3, 5 |
| Không đổi chữ thân; giữ bảng, ảnh, list, header/footer | 3, 4 |
| Khớp gần hai câu | 4 |
| Tách chữ, không sửa tên | 4 |
| Bảng không viền, gạch không phải `w:u` | 4 |
| Dưới ngưỡng thì giữ gốc, không chèn khối | 4, 5 |
| Bật/tắt và xem trước | 5 |
| JSON | 2, 5 |
| Làm trên bản sao, lỗi rõ | 5 |
| Endpoint mới, API cũ nguyên | 5 |
| PDF container riêng, tắt thì vẫn trả docx | 6, 7 |
| Năm test bắt buộc | 3 và 4 |

## Chỗ còn chưa rõ

- (d) Số/ký hiệu và địa danh/ngày đặt ở đâu trong bảng. Đang không dựng lại nếu chúng nằm trong vùng quét.
- (e) Tên style đề mục và giãn cách. Cỡ đề mục cũng chưa có trường pack; đang giữ cỡ trên run.
- (f) Chỗ đặt «Dựng lại quốc hiệu» và «Xem trước».
- NĐ 30 chưa có trường cỡ cơ quan chủ quản và tên đơn vị. Không thêm số trong các task này.
- Tỷ lệ gạch TT 68 là một khoảng. Viền dưới bám dòng chữ, không chọn 1/3 hay 1/2 cho đến khi pack có một số đích.
- `plain_paragraphs` chưa có route dán chữ.
- Ước lượng image converter 700 MB–1,1 GB giải nén là ước lượng, chưa đo bằng một lần build.
