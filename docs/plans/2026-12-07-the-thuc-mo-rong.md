# Kế hoạch triển khai mở rộng thể thức

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Kiểm tra thành phần thể thức NĐ 30, giãn dòng, số trang, và xem trang gốc cạnh trang đã sửa, rồi mới tới các bộ quy chuẩn và lối vào khác.

**Architecture:** Vai đoạn và luật dùng dữ liệu trong `backend/app/standards/`. Engine không chứa số mm, pt, hay câu mốc. Bộ quy chuẩn mới kế thừa `ND30_2020` bằng module Python. Giao diện vẫn một trang Next.js gọi FastAPI. Bản sửa xem từ blob `/api/fix`, không lưu tệp.

**Tech Stack:** Python, FastAPI, Pydantic, python-docx, pytest. Next.js 15, React 19, TypeScript, Tailwind. Docker Compose.

**Spec:** `docs/specs/2026-12-07-the-thuc-mo-rong.md`

## Global Constraints

- Desktop trước. Trang A4 theo `w:lastRenderedPageBreak` và `w:br w:type="page"`. Không chia trang bằng LibreOffice.
- Tô vàng cảnh báo, đỏ lỗi, đúng `start`/`end`. Cả đoạn khi offset null.
- Fixer không thêm cách đổi chữ. Giữ `date_format`, `extra_whitespace`, `national_motto` chỉ khi người dùng chọn. Chính tả chỉ khi duyệt từng chỗ và đã có nguồn từ điển.
- Không gửi chữ văn bản cho AI bên thứ ba. Không log nội dung tệp, không lưu tệp lâu dài.
- Thông số nằm trong `backend/app/standards/`, có trích dẫn, có test. Không hard-code trong engine.
- Next.js không dùng Prisma và không nối PostgreSQL. Không thêm thư viện khi task chưa được phép.
- Không sửa `backend/app/standards/bqp.py` cho đến khi Khánh chọn thông tư.
- Không chép mã, JSON, từ điển, hay câu chữ của Văn bản Pro.
- Code và commit tiếng Anh. Một task một commit trên nhánh `feat/...` hoặc `fix/...`, không commit thẳng `main`.
- PR tài liệu này không triển khai các task dưới.

## Review Focus

Năm tình huống spec chưa giao cho một test riêng, gắn vào task ghi bên cạnh:

- Bảng xen giữa hai đoạn làm lệch chỉ số đoạn giữa analyzer và `read-docx.ts`. Kỳ vọng hai đoạn vẫn cùng `paragraph_index`. Test ở task P0-1.
- Tệp chỉ có bảng bị báo "Đạt thể thức". Kỳ vọng một cảnh báo `unparsed_region`, không sửa chữ trong bảng. Test ở task P0-1.
- Fixer giãn dòng hoặc số trang đổi `run.text`. Kỳ vọng câu thân y nguyên. Test ở task P0-2 và P0-3.
- "Xem bản sửa" analyze lại bằng quy chuẩn khác với tờ gốc. Kỳ vọng cùng `standard_id`. Kiểm ở task P0-5.
- Ô chính tả bị nút tải về nuốt vì `auto_fixable`. Kỳ vọng `spelling` không auto và không nằm trong form `rules` của nút định dạng. Test ở task P1-3.

## P0

Làm tuần tự P0-1 → P0-2 → P0-3 vì cùng `analyzer.py` và `fixer.py`. P0-4 không có mã. P0-5 chờ spec một trang của designer; khung hai tờ không cần chờ P0-2.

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

### Task P0-4: Thông tư BQP

**Owner:** Khánh quyết định. Planner đã ghi ở spec. Không giao implementer.

**Files được phép sửa:** không có.

- [ ] Dừng. Không mở `bqp.py`. Không thêm id `bqp_68_2023`.

**Xong khi:** một trong ba phương án ở cuối plan được ghi vào spec bởi người được Khánh bảo. Việc đó không thuộc PR tài liệu hiện tại.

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

### Task P1-1: Ba bộ quy chuẩn

**Owner:** implementer sau khi Khánh xác nhận ba văn bản ở mục quyết định. Frontend-engineer chỉ sửa `FALLBACK_STANDARDS`.

**Files:** `backend/app/standards/base.py`, `dang_hd05.py`, `mat_tran_qd207.py`, `doan_hd29.py`, `__init__.py`, `backend/tests/test_standards_packs.py`, `frontend/src/app/page.tsx`.

**Xong khi:** hàm `inherit` sao chép NĐ 30 rồi ghi đè; mỗi số ghi đè có trích dẫn và một assert; bộ Đảng và bộ Đoàn không báo thiếu quốc hiệu nhà nước; `GET /api/standards` trả ba id mới; select vẫn hiện hai bộ cũ khi API tắt nhờ fallback đã cập nhật.

Không điền số mm/pt trong plan này. Người triển khai đọc văn bản gốc lúc làm.

### Task P1-2: Cảnh báo hiệu lực

**Owner:** implementer.

**Files:** `backend/app/standards/legal_effect.py`, `backend/app/engine/analyzer.py`, `backend/tests/test_legal_effect.py`.

**Xong khi:** bảng rỗng thì không issue; một dòng fixture tạo một cảnh báo đúng span; `fix_docx_bytes` không đổi câu đó; `auto_fixable` false. Dòng sản phẩm chỉ khi đã đối chiếu điều khoản trên bản gốc.

### Task P1-3: Chính tả có duyệt

**Owner:** implementer. Danh sách từ: chờ nguồn ở mục quyết định.

**Files:** `backend/app/standards/spelling.py`, `backend/app/engine/analyzer.py`, `backend/app/engine/fixer.py`, `backend/app/main.py`, `backend/tests/test_spelling.py`, `frontend/src/app/page.tsx`.

**Xong khi:** từ điển phát hành rỗng nếu chưa có nguồn; test dùng cặp từ fixture chứng minh duyệt một chỗ thì chỗ kia giữ nguyên; form `rules` của nút định dạng không chứa `spelling`; không gửi danh sách thay thế thì không đổi chữ.

### Task P1-4: PDF và dán chữ

**Owner:** implementer. Security-auditor trước khi thêm dòng vào `requirements.txt`. Frontend-engineer cho ô dán chữ.

**Files:** `backend/app/main.py`, `backend/app/engine/analyzer.py`, `backend/tests/test_inputs.py`, `frontend/src/app/page.tsx`, và `requirements.txt` chỉ sau khi duyệt.

**Xong khi:** clipboard còn file thì đường cũ; `pasted_text` và file cùng lúc thì 400; dán câu có ngày sai thì lỗi ngày, không lỗi lề, response có `input_kind=paste`; PDF chưa có thư viện đã duyệt thì chưa có endpoint PDF.

### Task P1-5: Chú thích Word

**Owner:** implementer. Frontend-engineer thêm một ô chọn.

**Files:** `backend/app/engine/comments.py`, `fixer.py`, `main.py`, `backend/tests/test_comments.py`, `frontend/src/app/page.tsx`.

**Xong khi:** `comments=1` và không chọn luật định dạng thì chữ đoạn giữ nguyên và có chú thích; nội dung chú thích lấy từ field issue hiện có; không thêm dependency.

### Task P1-6: Hồ sơ cơ quan

**Owner:** frontend-engineer (ô và localStorage), implementer (đọc form).

**Files:** `frontend/src/lib/agency-profile.ts`, `frontend/src/app/page.tsx`, `backend/app/main.py`, `backend/app/engine/analyzer.py`, `backend/tests/test_roles.py`.

**Xong khi:** khóa `vanban-agency-profile` chỉ ở trình duyệt; hồ sơ trống không báo sai tên; tên lệch thì một cảnh báo; fix không thay tên; server không ghi hồ sơ.

### Task P1-7: Văn bản mẫu

**Owner:** designer chỉ vị trí trên trang trống, frontend-engineer gắn, implementer xuất `.docx` giả.

**Files:** `frontend/public/samples/`, `frontend/src/app/page.tsx`, script tạo mẫu dưới `backend/tests/fixtures/` nếu cần.

**Xong khi:** mở mẫu chạy cùng `runAnalyze`; không có bài hướng dẫn mới; tệp mẫu không phải văn bản thật.

Song song được: P1-2, P1-5, P1-7 sau P0. P1-1 và P1-6 chờ vai đoạn đã vào mã và chờ quyết định ghi ở P1-1. P1-3 chờ nguồn từ điển cho dữ liệu, cơ chế test fixture làm được trước. P1-4 tách dán chữ và PDF: dán chữ không chờ thư viện.

## P2

Không task. Không file mã. Cần hướng sản phẩm từ Khánh trước khi viết spec riêng.

- OCR.
- Mẫu theo kỳ, văn bản định kỳ, tạo hàng loạt từ Excel.
- Sổ văn bản.
- Khóa bản phát hành và hình mờ.
- Chuẩn hóa Excel.
- AI trả phí.
- Tài khoản và cấp phép.
- Add-in Word.

Lý do dừng và câu cần hỏi nằm ở spec, mục P2.

## Self-review

Đã đối chiếu spec:

- P0 năm mục có task P0-1 đến P0-5. BQP cố ý không có diff.
- Giãn dòng, số trang, vai đoạn, xem song song, giới hạn bảng có test hoặc bước verifier.
- P1 bảy mục có owner, điều kiện xong, file. P2 không có task triển khai.
- Tên `classify_paragraphs`, `ParagraphRole`, `line_spacing`, `page_number`, `unparsed_region`, `input_kind`, `vanban-agency-profile` dùng thống nhất giữa spec và plan.
- Plan không chứa thân hàm phân loại và không chứa JSON quy tắc.

## Quyết định cho Khánh

1. Thông tư BQP: giữ 183/2020, thay bằng 68/2023, hay giữ 183 và thêm 68. Chưa chọn. Task P0-4 dừng.
2. Xác nhận Hướng dẫn 05-HD/VPTW (27/5/2026), Quyết định 207/QĐ-MTTW-BTT (29/8/2025), và bản đúng của Hướng dẫn 29-HD/TWĐTN-VP. Chưa ghi thông số.
3. Nguồn từ điển chính tả. Chưa chọn.
4. Hồ sơ cơ quan trên trình duyệt. Đề xuất của plan, chờ gật.
5. Chỉ văn bản mẫu và một dòng trống, không bài hướng dẫn. Đề xuất của plan, chờ gật.
