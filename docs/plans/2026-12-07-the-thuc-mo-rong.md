# Kế hoạch triển khai mở rộng thể thức

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Kiểm tra thành phần thể thức NĐ 30, giãn dòng, số trang, và xem trang gốc cạnh trang đã sửa, rồi mới tới các bộ quy chuẩn và lối vào khác.

**Architecture:** Vai đoạn và luật dùng dữ liệu trong `backend/app/standards/`. Engine không chứa số mm, pt, hay câu mốc. Bộ quy chuẩn mới kế thừa `ND30_2020` bằng module Python. Giao diện vẫn một trang Next.js gọi FastAPI. Bản sửa xem từ blob `/api/fix`, không lưu tệp.

**Tech Stack:** Python, FastAPI, Pydantic, python-docx, pytest. Next.js 15, React 19, TypeScript, Tailwind. Docker Compose.

**Spec:** `docs/specs/2026-12-07-the-thuc-mo-rong.md`

## Global Constraints

- Desktop trước. Trang A4 theo `w:lastRenderedPageBreak` và `w:br w:type="page"`. Không chia trang bằng LibreOffice.
- Tô vàng cảnh báo, đỏ lỗi, đúng `start`/`end`. Cả đoạn khi offset null.
- Fixer không thêm cách đổi chữ. Giữ `date_format`, `extra_whitespace`, `national_motto` chỉ khi người dùng chọn. Chính tả, sau P1, chỉ khi người dùng duyệt từng chỗ và từ nằm trong danh sách của repo.
- Không gửi chữ văn bản cho AI bên thứ ba. Không log nội dung tệp, không lưu tệp lâu dài.
- Thông số nằm trong `backend/app/standards/`, có trích dẫn, có test. Không hard-code trong engine. Số của Thông tư 68 và của ba bộ P1 chỉ ghi từ bản gốc, không từ nguồn thứ cấp, không bịa số điều.
- Next.js không dùng Prisma và không nối PostgreSQL. Postgres chỉ qua FastAPI ở task đăng nhập cuối P1. Không thêm thư viện khi task chưa được phép.
- `bqp.py` chỉ sửa trong task P0-4, và chỉ khi bản Thông tư 68 gốc có trong gói việc. Không đổi nhãn thành 68 nếu số vẫn là số đang ghi cho 183.
- Không chép mã, JSON, từ điển, hay câu chữ của Văn bản Pro.
- Code và commit tiếng Anh. Một task một commit trên nhánh `feat/...` hoặc `fix/...`, không commit thẳng `main`.
- PR tài liệu này không triển khai các task dưới.

## Review Focus

Năm tình huống spec chưa giao cho một test riêng, gắn vào task ghi bên cạnh:

- Bảng xen giữa hai đoạn làm lệch chỉ số đoạn giữa analyzer và `read-docx.ts`. Kỳ vọng hai đoạn vẫn cùng `paragraph_index`. Test ở task P0-1.
- Tệp chỉ có bảng bị báo "Đạt thể thức". Kỳ vọng một cảnh báo `unparsed_region`, không sửa chữ trong bảng. Test ở task P0-1.
- Fixer giãn dòng hoặc số trang đổi `run.text`. Kỳ vọng câu thân y nguyên. Test ở task P0-2 và P0-3.
- "Xem bản sửa" analyze lại bằng quy chuẩn khác với tờ gốc. Kỳ vọng cùng `standard_id`. Kiểm ở task P0-5.
- Ô chính tả bị nút tải về nuốt vì `auto_fixable`. Kỳ vọng `spelling` không auto và không nằm trong form `rules` của nút định dạng. Test ở task sau P1.

## P0

Làm tuần tự P0-1 → P0-2 → P0-3 vì cùng `analyzer.py` và `fixer.py`. Ba task đó không sửa `bqp.py`. P0-4 là di chuyển sang Thông tư 68, không chặn ba task trên, và dừng nếu chưa có bản gốc. P0-5 chờ spec một trang của designer; khung hai tờ không cần chờ P0-2.

### Task P0-1: Vai đoạn và thành phần NĐ 30

**Owner:** implementer. Sau đó code-reviewer, rồi test-engineer.

**Files:**

- Tạo: `backend/app/engine/roles.py`
- Tạo: `backend/tests/test_roles.py`
- Sửa: `backend/app/engine/models.py`
- Sửa: `backend/app/engine/analyzer.py`
- Sửa: `backend/app/engine/fixer.py`
- Sửa: `backend/app/standards/base.py`
- Sửa: `backend/app/standards/nd30_2020.py`
- Không sửa: `backend/app/standards/bqp.py`

**Interfaces:**

- Consumes: `DocumentStandard`, `analyze_docx_bytes`, `fix_docx_bytes`, chỉ số đoạn từ 1 của `doc.paragraphs`.
- Produces:
  - `ParagraphRole` với các giá trị `national_name`, `national_motto`, `issuing_agency`, `document_symbol`, `place_and_date`, `document_title`, `body`, `signature`, `recipients`, `unknown`
  - `classify_paragraphs(doc, standard) -> list[ParagraphRole]` cùng độ dài `doc.paragraphs`
  - `Issue.category` thêm `"component"`
  - `Issue.component: str | None`
  - Trường mốc trên `DocumentStandard`: tiền tố số ký hiệu, nhãn nơi nhận, cỡ và căn của từng thành phần P0. Giá trị lấy từ Phụ lục I NĐ 30, ghi mục vào module.

- [ ] **Step 1: Viết test đỏ**

Trong `backend/tests/test_roles.py`, dựng docx giả bằng python-docx, câu do dự án viết, không lấy mẫu của phần mềm khác. Assert:

- Công văn đủ khối: vai đúng cho quốc hiệu, tiêu ngữ, một dòng số, một dòng nơi nhận, một đoạn căn phải cuối, và đoạn thân dài.
- Thiếu dòng số: một issue `rule_id="document_symbol"`, `component="document_symbol"`, `auto_fixable` false.
- `fix_docx_bytes` trên tệp thiếu số không làm xuất hiện dòng số mới, và câu thân giữ nguyên.
- Đoạn thân 30 ký tự nằm giữa các thành phần có vai `body` và vẫn có thể phát `body_alignment` nếu chưa căn đều.
- Quốc hiệu in hoa không phát `font_size`.
- Hai đoạn cách nhau bởi một bảng: `paragraph_index` của đoạn sau là 2.
- Tệp chỉ có một bảng: có issue `rule_id="unparsed_region"`, chữ trong ô bảng sau fix giữ nguyên.

- [ ] **Step 2: Chạy test, thấy đỏ**

Run: `cd backend && python3 -m pytest tests/test_roles.py -q`

Kỳ vọng: FAIL vì chưa có `classify_paragraphs` hoặc chưa có rule.

- [ ] **Step 3: Implement tối thiểu**

Gán vai theo spec: khối đầu, khối thân, khối cuối; mốc chữ đọc từ chuẩn. Luật thân hiện có (`font_size`, `body_alignment`, `space_after`, `first_line_indent`) chỉ khi vai là `body`. `font_name` vẫn mọi đoạn có chữ. Thành phần thiếu thì một issue, không bịa chữ. Thành phần có sẵn thì sửa căn và cỡ được, không sửa câu ngoài luật `national_motto` cũ.

- [ ] **Step 4: Chạy test, thấy xanh**

Run: `cd backend && python3 -m pytest -q`

Kỳ vọng: PASS, gồm `test_engine.py` cũ.

- [ ] **Step 5: Commit**

```bash
git add backend/app/engine/roles.py backend/app/engine/models.py backend/app/engine/analyzer.py backend/app/engine/fixer.py backend/app/standards/base.py backend/app/standards/nd30_2020.py backend/tests/test_roles.py
git commit -m "feat: classify paragraphs and check NĐ 30 components"
```

**Xong khi:** các assert bước 1 đúng, pytest cả thư mục đạt, `bqp.py` không đổi.

### Task P0-2: Giãn dòng đoạn thân

**Owner:** implementer. Phụ thuộc P0-1.

**Files:**

- Sửa: `backend/app/engine/analyzer.py`
- Sửa: `backend/app/engine/fixer.py`
- Sửa: `backend/app/standards/nd30_2020.py` chỉ để ghi số mục, không đổi 1.0 / 1.5 / 1.15 nếu chưa được hỏi
- Sửa: `backend/tests/test_engine.py`

**Interfaces:**

- Consumes: `classify_paragraphs`, `standard.line_spacing_min`, `line_spacing_max`, `line_spacing_default`.
- Produces: issue `rule_id="line_spacing"`, category `paragraph`, chỉ trên vai `body`. Fixer đặt giãn dòng bội số bằng default.

- [ ] **Step 1: Viết test đỏ**

Đoạn thân Times 14pt, căn đều, thụt và khoảng sau đúng chuẩn, giãn 2.0: một issue `line_spacing`. Giãn 1.0 và 1.5: không issue `line_spacing`. Sau `fix_docx_bytes` với rule `line_spacing`: bội số bằng `line_spacing_default`, `paragraph.text` bằng câu đầu vào. Quốc hiệu giãn 2.0: không issue `line_spacing`.

- [ ] **Step 2: Chạy đúng test đó, thấy đỏ**

Run: `cd backend && python3 -m pytest tests/test_engine.py -q -k line_spacing`

- [ ] **Step 3: Implement**

Đọc `line_spacing_rule`. Bội số và single so với min/max. Exact và at-least ra cảnh báo, không tự đổi đơn vị. Nếu không chỉ được mục luật cho bộ số hiện có thì dừng, không sửa số.

- [ ] **Step 4: `cd backend && python3 -m pytest -q` PASS**

- [ ] **Step 5: Commit** `feat: check body line spacing from the standard`

**Xong khi:** bốn assert trên đúng và câu thân không đổi.

### Task P0-3: Số trang

**Owner:** implementer. Phụ thuộc P0-1. Làm sau P0-2.

**Files:**

- Sửa: `backend/app/standards/base.py`
- Sửa: `backend/app/standards/nd30_2020.py`
- Sửa: `backend/app/engine/analyzer.py`
- Sửa: `backend/app/engine/fixer.py`
- Tạo: `backend/tests/test_page_numbers.py`
- Không sửa ô xem trước để vẽ đầu trang trong task này

**Interfaces:**

- Consumes: `section.header`, `section.footer`, `page_count` từ `read_pagination`.
- Produces: trường số trang trên `DocumentStandard` (trang bắt đầu, vị trí, căn, cỡ min/max) có câu trích mục. Issue `rule_id="page_number"`, `paragraph_index` null, `section_index` đặt, severity error khi lệch bắt buộc. Fixer thêm trường PAGE và định dạng, không đổi chữ đoạn thân.

- [ ] **Step 1: Viết test đỏ**

Ghi vào test giá trị lấy từ hằng số chuẩn sau khi hằng số đã trích mục (assert so với hằng số, không so với số chép từ nơi khác). Hai trang không có trường PAGE ở đầu trang: một issue `page_number`. Một trang không có số: không issue. Sau fix, chữ mọi `paragraph.text` giữ nguyên và đầu trang có trường PAGE.

- [ ] **Step 2: `cd backend && python3 -m pytest tests/test_page_numbers.py -q` FAIL**

- [ ] **Step 3: Implement** theo trường chuẩn. Không vẽ số trang trên React trong task này.

- [ ] **Step 4: `cd backend && python3 -m pytest -q` PASS**

- [ ] **Step 5: Commit** `feat: check header page numbers without editing body text`

**Xong khi:** ba tình huống test đúng, tờ A4 chưa cần hiện dòng số.

### Task P0-4: Thay bộ quân sự bằng Thông tư 68/2023/TT-BQP

**Owner:** implementer. Sau đó test-engineer. Khánh đã chọn thay 183 bằng 68. Việc sửa mã là một PR code riêng, không nằm trong PR tài liệu này. Ghi chú nguồn: Thông tư 68 không nhắc 183; câu thay thế đang thấy là Thông tư 22/2021/TT-BQP. PR code phải đối chiếu câu đó trên bản gốc, không bịa số điều.

**Files:**

- Sửa: `backend/app/standards/bqp.py`
- Sửa: `backend/app/standards/__init__.py`
- Sửa: `frontend/src/app/page.tsx` (chỉ `FALLBACK_STANDARDS`)
- Sửa: `AGENTS.md` (câu mở đầu)
- Tạo: `backend/tests/test_standards_bqp.py`
- Không sửa trong P0-1, P0-2, P0-3

**Interfaces:**

- Consumes: `get_standard`, `BQP_STANDARD`.
- Produces: id `bqp_68_2023`. Id `bqp_183_2020` làm `get_standard` ném lỗi để API trả 400. Không alias.

- [ ] **Step 1: Dừng nếu chưa có bản Thông tư 68 gốc trong gói việc.** Không commit đổi tên. Không chép số từ bài tóm tắt.

- [ ] **Step 2: Viết test đỏ**

`get_standard("bqp_183_2020")` báo không tìm thấy. `get_standard("bqp_68_2023")` trả chuẩn có `reference` chứa `68/2023/TT-BQP`. Một test HTTP analyze với id cũ nhận 400.

- [ ] **Step 3: Với từng trường đang có trong `bqp.py`, đối chiếu bản gốc**

Khổ 210×297 và dung sai 2 mm; bốn lề (min, max, mặc định); phông; cỡ thân 14/14/14; giãn dòng 1.0–1.5 mặc định 1.15; khoảng sau 6 pt; thụt 10–12.7 mm mặc định 12.7 mm; câu mô tả 14 pt; quốc hiệu và tiêu ngữ đang lấy mặc định `DocumentStandard` vì file không ghi đè. Trường nào bản gốc không nói thì không để trong module như thể là quy định của 68. Số điều chỉ ghi khi bản gốc có số đó. Luật thành phần P0 trên bộ này cùng chờ bản gốc, không copy vị trí NĐ 30.

- [ ] **Step 4: Đổi id, tên, fallback, câu trong AGENTS.md.** Giữ comment rằng 183 không còn là chuẩn của app. Chưa ghi 183 vào bảng hiệu lực trừ khi bản gốc có câu thay thế và task sau thêm dòng đó.

- [ ] **Step 5: `cd backend && python3 -m pytest -q` PASS, rồi `cd frontend && npx tsc --noEmit` PASS**

- [ ] **Step 6: Commit** `feat: cite TT 68/2023 for the military standard`

**Xong khi:** API không còn phục vụ id 183; mọi số còn lại có trích dẫn từ bản gốc; không có số điều bịa.

### Task P0-5: Xem song song

**Owner:** designer, rồi frontend-engineer. Review: code-reviewer, ui-ux-agent, verifier.

**Files:**

- Tạo: `docs/specs/2026-12-07-xem-song-song.md` (designer, vài chục dòng, có phác bố cục)
- Sửa: `frontend/src/app/page.tsx`
- Sửa: `frontend/src/components/document-preview.tsx`
- Sửa: `frontend/src/app/globals.css`
- Tạo nếu cần tách: `frontend/src/components/document-compare.tsx`
- Không sửa: `backend/`

**Interfaces:**

- Consumes: `POST /api/fix` trả docx, `readDocxPreview`, `POST /api/analyze`, `DocumentPreview`.
- Produces: state bản sửa trong trang. Nút "Xem bản sửa". Tờ thứ hai dùng cùng highlight vàng/đỏ.

- [ ] **Step 1: Designer ghi spec ngắn** theo phác trong spec V1. Chốt khi nào hai tờ xếp dọc trong lúc cột lỗi vẫn ở bên phải. Không thêm đoạn hướng dẫn.

- [ ] **Step 2: Frontend, test thủ công trước khi sửa CSS lớn**

Xác nhận hành vi cũ: tải `.docx` vẫn một tờ và một cột lỗi.

- [ ] **Step 3: Thêm nút và tờ thứ hai**

Một lần bấm gọi fix với `rules` đang chọn và `standard_id` đang chọn, đọc blob, gọi analyze cùng `standard_id`. Đổi tệp hoặc đổi quy chuẩn thì xóa tờ đã sửa. "Sửa và tải về" giữ nguyên. Thu hồi object URL. Không ghi chữ vào localStorage. Nhóm lọc thêm `component: "Thành phần"` khi issue có category đó; category lạ vẫn hiện ở "Tất cả".

- [ ] **Step 4: `cd frontend && npx tsc --noEmit` PASS**

- [ ] **Step 5: Verifier** mở desktop và bề rộng dưới 1024px. Dán một tệp `.docx` từ clipboard vẫn analyze. Hai tờ không tràn ngang.

- [ ] **Step 6: Commit** `feat: show the original page beside the fixed page`

**Xong khi:** một lần bấm hiện hai tờ A4, lỗi còn lại tô trên tờ đã sửa, không có request nào mang chữ tới máy chủ khác ngoài FastAPI của app.

## P1

Mỗi task dưới đây bắt đầu bằng test đỏ rồi mới mã, cùng kiểu P0. Chi tiết assert viết lúc mở task, bám spec. Không làm trong PR tài liệu.

### Task P1-1: Bộ Mặt trận và bộ Đảng

**Owner:** implementer. Frontend-engineer chỉ sửa `FALLBACK_STANDARDS`. Không làm trong PR tài liệu. Không sửa `bqp.py` (PR code Thông tư 68 là việc khác).

**Files:** `backend/app/standards/base.py`, `dang_hd05.py`, `mat_tran_qd207.py`, `__init__.py`, `backend/tests/test_standards_packs.py`, `frontend/src/app/page.tsx`. Không tạo `doan_hd29.py`.

Bảng đủ trích dẫn: `docs/sources/qd207-2025-mttq.md` và `docs/sources/dang-qd399-hd05.md`. Spec có bảng ghi đè. Tóm tắt để test bám:

Mặt trận, QĐ 207/QĐ-MTTW-BTT ngày 29/8/2025, thay QĐ 2260/2018:

- Lề trái 28–35 mm (Điều 17 khoản 3).
- Tên cơ quan ban hành cỡ 14, đậm, kẻ dưới dài bằng dòng chữ (Điều 18 khoản 2.2).
- Tên loại cỡ 15–16 (Điều 18 khoản 5.3).
- Số đánh theo nhiệm kỳ và theo loại, con số in đậm (Điều 18 khoản 3).
- Số trang ở lề dưới (Điều 17 khoản 5). Cỡ 13 hoặc 14 đều đạt.
- Ký hiệu riêng theo Phụ lục V, gồm QĐi, không dùng QyĐ của NĐ 30.
- Quyền hạn TM., KT., TL. không đậm. Nơi nhận: nhãn 12 nghiêng đậm, danh sách 11.

Đảng: QĐ 399-QĐ/TW ngày 09/01/2026 chỉ có thành phần và thể loại, không có số trình bày. HD 05-HD/VPTW ngày 27/5/2026 là kỹ thuật, thay HD 36/2018:

- Tiêu đề "ĐẢNG CỘNG SẢN VIỆT NAM" cỡ 15 đậm. Không quốc hiệu.
- Dấu `*` dưới tên cơ quan. Lề cố định 20/20/30/15 mm.
- Giãn dòng Exactly 18–22 pt, thụt khoảng 10 mm.
- T/M, K/T, T/L. "Nơi nhận" cỡ 14, đứng, gạch chân.
- Dấu bản sao giấy 80×50 mm.
- Ký hiệu đã nêu: QĐ (cả quyết định và quy định), CT, CTr, TT, TTr.

**QĐ 207, quyết định của Khánh ngày 07/12/2026:** nhận cả hai giá trị. Kiểm tra không báo lỗi nếu trường khớp lời văn hoặc khớp Phụ lục III.

| Trường | Lời văn | Phụ lục III | Hợp được chấp nhận | Fixer đặt khi không khớp bên nào |
|---|---|---|---|---|
| Cỡ số, ký hiệu | Điều 18 khoản 3.3: 13 | 14 | 13 hoặc 14 | 14 |
| Cỡ số trang | Điều 17 khoản 5: 13–14 | 14 | 13 hoặc 14 | 14 |
| Cỡ khối liên hệ | Điều 18 khoản 13: 11–12 | 11 | 11 hoặc 12 | 11 |

Fixer không đổi trường đã khớp một trong hai nguồn. Không trộn giá trị khác Phụ lục III vào chỗ phải sửa. Luật này viết để lần triển khai P1 sau dùng; PR tài liệu không code.

**HD 05:** ký hiệu TB và CL để trống. Không điền Thông báo, Tuyên bố, Cương lĩnh hay Chiến lược.

**Đoàn:** Hướng dẫn 29-HD/TWĐTN-VP vẫn chưa có bản gốc. Không điền số.

**Xong khi:** test một cỡ 13 và một cỡ 14 của số ký hiệu đều không lỗi; cỡ 12 thì lỗi và fixer đặt 14; cỡ liên hệ 12 không lỗi, cỡ 10 thì fixer đặt 11; TB và CL không có trong module; không có module Đoàn; pytest đạt.

### Task P1-2: Cảnh báo hiệu lực

**Owner:** implementer.

**Files:** `backend/app/standards/legal_effect.py`, `backend/app/engine/analyzer.py`, `backend/tests/test_legal_effect.py`.

**Xong khi:** bảng rỗng thì không issue; một dòng fixture tạo một cảnh báo đúng span; `fix_docx_bytes` không đổi câu đó; `auto_fixable` false. Được phép ghi ba dòng đã có câu trong bản gốc: QĐ 2260/2018 thay bằng QĐ 207 Điều 2; HD 36 ngày 04/3/2018 thay bằng HD 05 Phần III mục 1 (không lấy ngày khác mà QĐ 207 ghi cho cùng số 36); QĐ 66/2017 và QĐ 223/2020 thay bằng QĐ 399 Điều 18 khoản 2.

### Task P1-3: PDF và dán chữ

**Owner:** implementer. Security-auditor trước khi thêm dòng vào `requirements.txt`. Frontend-engineer cho ô dán chữ.

**Files:** `backend/app/main.py`, `backend/app/engine/analyzer.py`, `backend/tests/test_inputs.py`, `frontend/src/app/page.tsx`, và `requirements.txt` chỉ sau khi duyệt.

**Xong khi:** clipboard còn file thì đường cũ; `pasted_text` và file cùng lúc thì 400; dán câu có ngày sai thì lỗi ngày, không lỗi lề, response có `input_kind=paste`; PDF chưa có thư viện đã duyệt thì chưa có endpoint PDF.

### Task P1-4: Chú thích Word

**Owner:** implementer. Frontend-engineer thêm một ô chọn.

**Files:** `backend/app/engine/comments.py`, `fixer.py`, `main.py`, `backend/tests/test_comments.py`, `frontend/src/app/page.tsx`.

**Xong khi:** `comments=1` và không chọn luật định dạng thì chữ đoạn giữ nguyên và có chú thích; nội dung chú thích lấy từ field issue hiện có; không thêm dependency.

### Task P1-5: Hồ sơ khách trên IndexedDB

**Owner:** frontend-engineer. Implementer chỉ nhận ba chuỗi trên analyze/fix nếu form chưa có chỗ đọc. Phụ thuộc vai `issuing_agency`.

**Files:** `frontend/src/lib/agency-profile.ts`, `frontend/src/app/page.tsx`, `backend/app/main.py`, `backend/app/engine/analyzer.py`, `backend/tests/test_roles.py`.

**Xong khi:** database IndexedDB `vanban-checker`, store `agency-profiles`; tải lại trang khách vẫn còn hồ sơ; server không có bảng hồ sơ ở task này; hồ sơ trống không báo sai tên; tên lệch thì một cảnh báo; fix không thay tên trong file. Không dùng localStorage cho hồ sơ.

### Task P1-6: Đăng nhập tối thiểu và hồ sơ trên server

**Pha:** cuối P1, trước mọi mục P2. Kéo khỏi mục P2 "tài khoản và cấp phép".

**Owner:** implementer. Devops thêm Postgres vào `docker-compose.yml`. Frontend-engineer làm form đăng nhập và nút import. Security-auditor trước merge. Test-engineer xem test phân quyền.

**Files:** `backend/app/models/`, `backend/alembic/`, `backend/app/auth.py`, `backend/app/agency_profiles.py`, `backend/app/main.py`, `backend/tests/test_auth.py`, `backend/tests/test_agency_profiles.py`, `docker-compose.yml`, `frontend/src/lib/agency-profile.ts`, `frontend/src/app/page.tsx`. Không Prisma trong Next.

**Model:** `users` (`id`, `email` duy nhất, `password_hash`, `created_at`); `sessions` (`id`, `user_id`, `token_hash`, `expires_at`, `created_at`); `agency_profiles` (`id`, `user_id`, `display_name`, `agency_name`, `agency_abbrev`, `place_name`, `created_at`, `updated_at`). Cookie `vanban_session` httpOnly, Secure ở production, SameSite Lax.

**API:** `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`; `GET|POST /api/agency-profiles`, `PATCH|DELETE /api/agency-profiles/{id}`; `POST /api/agency-profiles/import`. Analyze/fix của user đăng nhập nhận `agency_profile_id` và đọc dòng của đúng user.

**Validate:** email ≤ 254; mật khẩu 8–128; tên hồ sơ, tên cơ quan, địa danh ≤ 200; viết tắt ≤ 50; tối đa 20 hồ sơ mỗi user; import ≤ 20 mỗi request; chặn ký tự điều khiển.

**Security review:** query luôn theo `user_id` session; id người khác trả 404; không lấy `user_id` từ body; không log mật khẩu, token, chữ văn bản; auditor chốt CSRF trước merge; gói băm mật khẩu chỉ thêm sau khi auditor ghim version; CORS không nới origin; import chỉ sau nút bấm, id server là id mới.

**Xong khi:** user A không đọc hồ sơ của B; khách chưa có dòng server; import tạo dòng của người vừa đăng nhập và không tự chạy; pytest và một lần security review không còn mục Critical về phân quyền.

### Task P1-7: Văn bản mẫu

**Owner:** designer chỉ vị trí trên trang trống, frontend-engineer gắn, implementer xuất `.docx` giả.

**Files:** `frontend/public/samples/`, `frontend/src/app/page.tsx`, script tạo mẫu dưới `backend/tests/fixtures/` nếu cần.

**Xong khi:** mở mẫu chạy cùng `runAnalyze`; không có bài hướng dẫn; tệp mẫu không phải văn bản thật. Khánh đã chốt mức chữ này.

Song song được: P1-2, P1-4, P1-7 sau P0. P1-1 làm được cho Mặt trận và Đảng; Đoàn chưa có số; TB và CL của HD 05 để trống. P1-5 sau vai đoạn. P1-6 sau P1-5, cuối P1. P1-3 tách dán chữ và PDF: dán chữ không chờ thư viện. P0-4 không làm trong PR tài liệu.

## Sau P1 — từ điển của dự án

Không phải task P1. Danh sách từ nằm trong repo, do dự án sở hữu. Không từ điển ngoài.

**Owner:** implementer, rồi test-engineer.

**Files:** `backend/app/standards/spelling_words.py`, `backend/app/engine/analyzer.py`, `backend/app/engine/fixer.py`, `backend/app/main.py`, `backend/tests/test_spelling.py`, `frontend/src/app/page.tsx`.

**Xong khi:** issue `spelling` có `auto_fixable` false; duyệt một chỗ trong hai chỗ thì chỗ kia giữ nguyên; form `rules` của nút định dạng không chứa `spelling`; không gửi danh sách thay thế thì chữ không đổi.

## P2

Không task. Không file mã. Cần hướng sản phẩm từ Khánh trước khi viết spec riêng.

- OCR.
- Mẫu theo kỳ, văn bản định kỳ, tạo hàng loạt từ Excel.
- Sổ văn bản.
- Khóa bản phát hành và hình mờ.
- Chuẩn hóa Excel.
- AI trả phí.
- Cấp phép và bán hàng. Đăng nhập tối thiểu đã ở task P1-6.
- Add-in Word.

Lý do dừng và câu cần hỏi nằm ở spec, mục P2.

## Self-review

Đã đối chiếu spec:

- P0 vẫn năm task. P0-4 giờ là di chuyển sang Thông tư 68, cổng bằng bản gốc, không còn là quyết định mở.
- Giãn dòng, số trang, vai đoạn, xem song song, giới hạn bảng có test hoặc bước verifier.
- P1-1 có số cho QĐ 207 và HD 05. Ba cỡ lệch của QĐ 207 nhận cả hai nguồn; fixer sau này chỉ sửa chỗ không khớp về giá trị Phụ lục III. TB và CL để trống. P0-4 vẫn là PR code khác.
- Chính tả vẫn sau P1. Hồ sơ khách là P1-5, đăng nhập là P1-6.
- Tên `classify_paragraphs`, `ParagraphRole`, `line_spacing`, `page_number`, `unparsed_region`, `input_kind`, `bqp_68_2023`, `agency_profiles` dùng thống nhất giữa spec và plan.
- Plan không chứa thân hàm phân loại và không chứa JSON quy tắc.

## Đã chốt

1. Bộ quân sự là Thông tư 68/2023/TT-BQP, thay 183. Số chờ bản gốc. Task P0-4.
2. QĐ 207 và cặp QĐ 399 + HD 05 đã có bảng. HD 29 vẫn chờ bản gốc.
3. Từ điển chính tả của dự án, trong repo, sau P1.
4. Hồ sơ người đăng nhập trên server; khách dùng IndexedDB; import chỉ khi bấm. Cuối P1.
5. Văn bản mẫu và một dòng trạng thái rỗng. Không bài hướng dẫn.

Đã chốt thêm 07/12/2026: QĐ 207 nhận cả cỡ lời văn và cỡ Phụ lục III cho số ký hiệu, số trang và khối liên hệ. Vẫn để trống: ký hiệu TB và CL của HD 05.
