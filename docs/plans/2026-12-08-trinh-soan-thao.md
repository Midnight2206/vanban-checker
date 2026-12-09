# Kế hoạch trình soạn thảo trong ứng dụng

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Người dùng sửa chữ của một đoạn hoặc một ô bảng trên tờ đang xem, ghi lại vào `.docx` mà không mất định dạng run, rồi phân tích lại bằng `/api/analyze`.

**Architecture:** Hướng A trong spec. Frontend sửa một đoạn trên preview hiện có và gửi chữ thuần. `apply_text_edits` sửa `run.text` theo offset. `POST /api/edit` trả byte docx. Client thay bản đang làm việc, hoàn tác trong RAM, và gọi lại analyze. Ba route cũ không đổi.

**Tech Stack:** Python, FastAPI, Pydantic, python-docx 1.1.2, pytest, `difflib`. Next.js 15, React 19, TypeScript, Tailwind. Không thư viện mới. Không container mới.

**Spec:** `docs/specs/2026-12-08-trinh-soan-thao.md`

Chưa triển khai. Khánh duyệt spec và plan trước. Task dưới đây chỉ chạy sau khi được duyệt. PR tài liệu không làm các task đó.

## Global Constraints

- Không đổi hành vi `POST /api/analyze`, `POST /api/fix`, `POST /api/normalize`.
- `Issue.paragraph_index` và preview đoạn thân đếm từ 1. `applied[].paragraph_index` của normalize đếm từ 0. Nhảy từ normalize thì cộng 1.
- Không gán `paragraph.text`. Không thêm, không xóa đoạn. Không đổi `pPr`.
- Không gửi chữ ra dịch vụ bên ngoài. Không log nội dung sửa hoặc nội dung tệp. Không lưu tệp sau response.
- Trần file 15 MB. JSON `edits` tối đa 1_000_000 byte. Mỗi `text` tối đa `max(len(cũ) * 4, 20_000)` và không quá 100_000 ký tự. Gói kết quả quá 15 MB thì 413.
- Không thư viện mới, không image mới, không cổng host mới. Compose vẫn mặc định 3000/8000. Máy Khánh dùng 4100/4101. Không đụng LibreOffice.
- Desktop: `.app-frame` giữ `100dvh` và `overflow: hidden`. Không thêm `overflow: auto` lên ô sửa. Cuộn vẫn là `.step-column`, `.desk` hoặc `.sheet-scroll`, và `.issue-scroll`.
- Dưới 1100px không khóa lại trang thành `100dvh`. Ô sửa ít nhất 16px.
- Fixer không nhận thêm luật đổi chữ. Chỉ số đoạn sau một lần sửa phải giữ nguyên với các đoạn không bị xóa cấu trúc.
- Không đụng nhánh `cursor/spelling-dictionary-spec-cf55` và PR #11.
- Code và commit tiếng Anh. Một task một commit trên nhánh `feat/…` hoặc `fix/…`, không commit thẳng `main`.
- Giao diện: designer chốt spec ngắn trước, `frontend-engineer` sửa lớp hiển thị. Task backend giao `implementer`.

## Review Focus

Năm tình huống spec không muốn bị trượt, mỗi tình huống có test ở task ghi bên:

- Gán cả đoạn làm mất run đậm. Kỳ vọng chèn trong run đậm thì run thường bên cạnh giữ nguyên chữ và run đậm vẫn đậm. Test ở task 1.
- Sửa ô bảng làm lệch chỉ số đoạn thân đứng sau. Kỳ vọng `paragraph_index` của đoạn sau vẫn là số cũ khi analyze. Test ở task 1.
- Người dùng xóa tab và server vẫn 200. Kỳ vọng 400, tab còn trong file gốc, response không phải file đã mất tab. Test ở task 1 và task 2.
- `tab_kept.paragraph_index == 3` bị đem đi sửa đoạn 3. Kỳ vọng đích preview là đoạn 4. Test ở task 3.
- Ô sửa `overflow: auto` tạo thanh cuộn thứ hai trong `.desk`, hoặc ô sửa trên đoạn cắt trang chỉ gửi một lát. Kỳ vọng không có overflow auto, và chuỗi gửi đi là `plain` cả đoạn. Kiểm ở task 5.

## Thứ tự

Task 1 rồi task 2, vì route gọi engine. Task 3 song song với task 1, không chung file. Task 4 sau khi Khánh duyệt, trước task 5. Task 5 rồi task 6.

Không làm task giao diện trong cùng commit với engine.

### Task 1: Splice chữ trên run

**Owner:** implementer. Sau đó code-reviewer, rồi test-engineer.

**Files:**

- Tạo: `backend/app/engine/edit_text.py`
- Tạo: `backend/tests/test_edit_text.py`
- Không sửa: `backend/app/engine/analyzer.py`, `fixer.py`, `normalize_paragraphs.py`, `backend/app/main.py`

**Interfaces:**

- Consumes: `docx.Document`, `paragraph.text`, `run.text`, `run._element`.
- Produces:
  - `EditTarget` với `kind` là `"body"` hoặc `"cell"`. Body có `paragraph_index: int` từ 1. Cell có `table_index`, `row`, `cell`, `paragraph_index`, tất cả từ 1, `cell` đếm ô preview đang vẽ.
  - `TextEdit(target: EditTarget, text: str)`
  - `class EditRejected(Exception)` với `code: str`
  - `apply_text_edits(document, edits: list[TextEdit]) -> None`. Sửa tại chỗ. Ném `EditRejected` trước khi ghi run nếu bất kỳ đích nào không hợp lệ. Đoạn nào `text` bằng `paragraph.text` thì bỏ qua.

- [ ] **Step 1: Viết test đỏ**

Trong `backend/tests/test_edit_text.py`, dựng docx bằng python-docx, câu do dự án viết.

- `test_single_run_replaces_one_word_and_keeps_neighbors`: hai đoạn. Sửa đoạn 1. Đoạn 2 giữ nguyên `text`. Run đoạn 1 còn một phần tử, `rPr` còn bold nếu đầu vào đậm.
- `test_insert_inside_bold_run_keeps_plain_run`: đoạn gồm run `"Xin "` thường và run `"chào"` đậm. `text` mới là `"Xin chào!"`. Run 1 vẫn `"Xin "`, không đậm. Run 2 là `"chào!"` và vẫn đậm.
- `test_delete_can_span_two_text_runs`: `"abcd"` + `"efgh"`, text mới `"abgh"`. Run 1 `"ab"`, run 2 `"gh"`, mỗi run giữ bold riêng.
- `test_tab_deletion_raises_and_leaves_text`: đoạn có tab giữa câu. `apply_text_edits` với chuỗi không còn tab ném `EditRejected`. `paragraph.text` sau exception vẫn chứa tab.
- `test_drawing_relationship_count_unchanged`: đoạn có một ảnh và một text run. Sửa text run. Số part `word/media/` không đổi.
- `test_cell_edit_does_not_shift_body_index`: đoạn, rồi một bảng 1 ô, rồi một đoạn. Sửa ô. `analyze_docx_bytes` vẫn thấy đoạn sau bảng ở `paragraph_index` cũ (đoạn thân thứ hai của `doc.paragraphs`).
- `test_missing_index_raises`: `paragraph_index` 99 ném `EditRejected`, đoạn 1 không đổi.
- `test_no_text_run_rejects_new_text`: đoạn chỉ có ảnh. Chuỗi khác rỗng thì `EditRejected`.
- `test_identical_text_is_noop`: cùng chuỗi thì XML text của run không đổi.

- [ ] **Step 2: Chạy test, thấy đỏ**

Run: `cd backend && python3 -m pytest tests/test_edit_text.py -q`

Kỳ vọng: FAIL vì chưa có `apply_text_edits`.

- [ ] **Step 3: Implement**

`SequenceMatcher` trên chuỗi cũ và chuỗi mới. Áp opcode lên text run. Chữ chèn nhận `rPr` của run tại chỗ chèn, hoặc text run liền trước nếu đứng ở ranh giới sau run đó. Không tạo run mới. Không đụng tab, break, drawing. Một đích hỏng thì không sửa run nào (tính trên bản sao thao tác: nếu cần, áp vào document chỉ sau khi mọi đích đã kiểm tra xong trên danh sách opcode).

- [ ] **Step 4: Chạy test, thấy xanh**

Run: `cd backend && python3 -m pytest -q`

Kỳ vọng: PASS, gồm `test_engine.py` và `test_normalize_api.py`.

- [ ] **Step 5: Commit**

```bash
git add backend/app/engine/edit_text.py backend/tests/test_edit_text.py
git commit -m "feat: edit paragraph text without dropping run formatting"
```

**Xong khi:** chín assert trên đúng, pytest cả thư mục đạt, ba file engine cũ không nằm trong commit.

### Task 2: POST /api/edit

**Owner:** implementer. Phụ thuộc task 1.

**Files:**

- Sửa: `backend/app/main.py` — chỉ thêm route và helper đọc JSON. Không sửa thân `api_analyze`, `api_fix`, `api_normalize`.
- Tạo: `backend/tests/test_edit_api.py`

**Interfaces:**

- Consumes: `apply_text_edits`, `EditRejected`, `_validate_docx`.
- Produces: `POST /api/edit`, multipart `file` + `edits`. 200 là byte docx, content-type `application/vnd.openxmlformats-officedocument.wordprocessingml.document`, tên file gốc trong `Content-Disposition`. 400 khi JSON hỏng, chỉ số hỏng, hoặc `EditRejected`. 413 khi file vào hoặc gói ra vượt 15 MB.

- [ ] **Step 1: Viết test đỏ**

Trong `backend/tests/test_edit_api.py`:

- `test_edit_returns_docx_and_keeps_other_paragraph`: 200, hai byte đầu `PK`, đoạn không sửa giữ nguyên chữ, tên tải về không có `_da_chuan_hoa`.
- `test_bad_index_is_400`: body không phải zip đã sửa, hoặc status 400 và không có content-type docx.
- `test_tab_edit_is_400`: 400.
- `test_oversized_json_is_400`: chuỗi `edits` dài hơn 1_000_000 byte thì 400.
- `test_analyze_fix_normalize_contracts_hold`: copy ba assert từ `test_normalize_api.py` (`test_analyze_contract_unchanged`, `test_fix_endpoint_still_returns_docx`, `test_tab_warning_copy`) và gọi lại. Analyze không có `docx_base64`. Fix vẫn là docx. Normalize vẫn có đúng một `cần kiểm tra thủ công` với file tab giữa dòng.

- [ ] **Step 2: `cd backend && python3 -m pytest tests/test_edit_api.py -q` FAIL**

- [ ] **Step 3: Implement route**

Đọc file, validate như analyze, parse JSON vào `list[TextEdit]`, gọi `apply_text_edits`, lưu `BytesIO`, chặn 15 MB. `except EditRejected` thành 400 với `detail` tiếng Việt ngắn, không nhét câu văn bản vào `detail`. Không `logger` nào nhận `text` hay `paragraph.text`.

- [ ] **Step 4: `cd backend && python3 -m pytest -q` PASS**

- [ ] **Step 5: Commit** `feat: add edit endpoint that returns the modified docx`

**Xong khi:** route mới đạt, và diff của ba hàm cũ là rỗng.

### Task 3: Địa chỉ ô và hàm nhảy

**Owner:** implementer cho mapper thuần, vì không đụng layout. Song song với task 1. Không sửa `page.tsx`.

**Files:**

- Sửa: `frontend/src/lib/read-docx.ts` — thêm `tableIndex: number` trên `DocTable`, đếm từ 1 theo `w:tbl` con của body. Đoạn trong ô vẫn `index: -1`.
- Tạo: `frontend/src/lib/edit-target.ts`
- Tạo: `frontend/tests/edit-target.test.mjs`
- Sửa: `frontend/package.json` script `test` để thêm file mới, nếu script đang liệt kê từng file.

**Interfaces:**

- Produces:
  - `editTargetFromIssue(issue: { paragraph_index: number | null; start: number | null; current_value?: string; component?: string | null }): { kind: "body"; paragraph_index: number; caret: number } | null`
  - `editTargetFromNormalize(report: { warnings: string[]; applied: { kind: string; paragraph_index: number }[] }): { kind: "body"; paragraph_index: number; caret: number } | null`
  - `null` khi không có đoạn để sửa.

- [ ] **Step 1: Viết test đỏ**

`frontend/tests/edit-target.test.mjs`, chạy bằng `node --test`:

- Issue `paragraph_index: 4`, `start: 2` → `{ kind: "body", paragraph_index: 4, caret: 2 }`.
- Issue `paragraph_index: null`, `current_value: "Không có"` → `null`.
- `applied` một phần tử `tab_kept` với `paragraph_index: 3`, warnings có `cần kiểm tra thủ công` → đoạn 4, caret 0.
- Report chỉ có warning `Giữ nguyên khối quốc hiệu.` và `applied` rỗng → `null`.
- `header_block` không thành đích sửa.

Thêm một test XML tối thiểu cho `parseDocumentXml`: một đoạn, một bảng, một đoạn. `tableIndex` của bảng là 1. Hai đoạn có `index` 1 và 2. Đoạn trong ô có `index` -1.

- [ ] **Step 2: `cd frontend && npm test` FAIL trên file mới**

- [ ] **Step 3: Implement hai hàm và `tableIndex`**

`editTargetFromNormalize` lấy `tab_kept` đầu tiên và cộng 1. Không đọc chữ cảnh báo để đoán số đoạn. Bỏ qua `header_block`.

- [ ] **Step 4: `cd frontend && npm test` và `npx tsc --noEmit` PASS**

- [ ] **Step 5: Commit** `feat: map analyzer and normalize warnings to a paragraph`

**Xong khi:** normalize 0-based thành preview 1-based, và chỉ số đoạn thân không đổi vì bảng.

### Task 4: Spec giao diện một trang

**Owner:** designer. Không sửa mã ứng dụng. Làm sau khi Khánh duyệt, trước task 5.

**Files:**

- Tạo: `docs/specs/2026-12-08-trinh-soan-thao-giao-dien.md`

**Interfaces:**

- Consumes: mục «Ô sửa» của spec chính.
- Produces: trang spec nói vị trí nút Hoàn tác / Làm lại / Tải về trên `.vbar`, trạng thái focus của đoạn đang sửa, và câu lỗi khi server 400. Không thêm đoạn hướng dẫn. Không đọc `frontend-design`.

Nội dung tối đa một trang. Không chọn lại hướng A. Không thêm thanh cuộn.

- [ ] **Step 1: Viết spec ngắn**

- [ ] **Step 2: Commit** `docs: specify the in-paragraph editor chrome`

**Xong khi:** frontend-engineer làm task 5 mà không phải quyết định vị trí nút.

### Task 5: Ô sửa trong tờ giấy

**Owner:** frontend-engineer. Phụ thuộc task 3 và task 4. Không gọi API ở task này. Không sửa `backend/`.

**Files:**

- Tạo: `frontend/src/components/paragraph-editor.tsx`
- Sửa: `frontend/src/components/document-preview.tsx`
- Sửa: `frontend/src/app/globals.css`
- Không sửa: `frontend/src/app/page.tsx` ở task này

**Interfaces:**

- Consumes: `DocParagraph.plain` cả đoạn, không phải lát cắt; `editTargetFromIssue`.
- Produces: props mới trên `DocumentPreview`:
  - `editing: { kind: "body"; paragraph_index: number } | { kind: "cell"; table_index: number; row: number; cell: number; paragraph_index: number } | null`
  - `onEditStart(target)`
  - `onEditCommit(target, text: string)`
  - `onEditCancel()`
  Editor đọc `textContent`. Enter gọi commit. Escape gọi cancel. Không tách đoạn.

- [ ] **Step 1: Dựng ô trong preview**

Khi `editing.kind === "body"` và `block.index` trùng, vẽ editor với `plain` đầy đủ của block gốc, trước khi cắt trang. Ẩn lát tiếp theo của cùng `index`. Ô bảng dùng `tableIndex`, hàng, ô, và thứ tự đoạn trong ô (từ 1). Đoạn `pageBreakOnly` không nhận editor.

CSS: `.para-editor` không có `overflow: auto` hay `overflow: scroll`. Không đổi `.app-frame`, `.desk`, `.sheet-scroll`, `.issue-scroll`, `.step-column` ngoài việc để chữ editor kế thừa phông đoạn. Thêm `font-size: max(16px, …)` cho ô sửa dưới 1100px nếu cỡ đoạn nhỏ hơn.

- [ ] **Step 2: `cd frontend && npx tsc --noEmit` PASS**

- [ ] **Step 3: Commit** `feat: edit a preview paragraph in place`

**Xong khi:** ô nằm trong tờ, một đoạn cắt trang chỉ có một chuỗi đầy đủ, và không có thanh cuộn mới trên ô.

### Task 6: Ghi, phân tích lại, hoàn tác, tải về

**Owner:** frontend-engineer cho phần nối UI. Phụ thuộc task 2 và task 5. Không đổi contract ba route cũ.

**Files:**

- Sửa: `frontend/src/app/page.tsx`
- Sửa: `frontend/src/components/viewer-panel.tsx`
- Sửa: `frontend/src/components/document-preview.tsx` chỉ để nối callback đã khai báo ở task 5, nếu task 5 để callback trống

**Interfaces:**

- Consumes: `POST /api/edit`, `runAnalyze`, `editTargetFromIssue`, `editTargetFromNormalize`.
- Produces: chồng undo/redo tối đa 20 `ArrayBuffer` trong tab. Nạp file mới thì xóa.

- [ ] **Step 1: Nối bấm lỗi với ô sửa**

`chooseIssue`: nếu `editTargetFromIssue` khác null, đặt `editing` và focus ô sau khi cuộn. Nếu null, giữ cuộn hiện tại, không mở ô.

- [ ] **Step 2: Commit gọi /api/edit rồi analyze**

FormData `file` là bản đang làm việc, `edits` là JSON một phần tử. 200: đẩy byte cũ vào undo, xóa redo, thay `file`, gọi `runAnalyze` với cùng `standardId`. 400 hoặc 413: đưa `detail` vào `errorMsg` đang có, giữ nguyên file, giữ ô sửa. Không gửi analyze bằng chữ chưa lưu.

- [ ] **Step 3: Hoàn tác, làm lại, tải về**

Hai nút trên `.vbar`, theo spec task 4. Hoàn tác và làm lại chỉ đổi `file` rồi `runAnalyze`, không gọi `/api/edit`.

«Tải về»: nếu `fixedBlob` còn (chưa bị `runAnalyze` xóa) thì tải blob đó với tên `_da_chuan_hoa`. Ngược lại tải bản đang làm việc với tên hiện tại. Nút bật khi có file.

- [ ] **Step 4: Không gọi /api/normalize**

Hàm `editTargetFromNormalize` chỉ được dùng nếu sau này có report trong bộ nhớ. Task này không thêm fetch normalize. Nếu Khánh đã chọn câu 7 là có, dừng task và hỏi lại trước khi thêm hàng vào danh sách lỗi.

- [ ] **Step 5: `npx tsc --noEmit` và `npm run build` PASS**

- [ ] **Step 6: Commit** `feat: reanalyze the working docx after an inline edit`

**Xong khi:** một vòng sửa trên desktop cập nhật issue bằng analyze cũ, hoàn tác trả byte cũ, và tải được docx mà không cần bấm chuẩn hóa trước.

## Việc sau các task

Không nằm trong commit của task:

- code-reviewer đọc diff, gồm `web-design-guidelines` vì có giao diện.
- ui-ux-agent sau code-reviewer, thứ tự `web-design-guidelines`, `accessibility-compliance`, `ui-ux-pro-max`. Không đọc `frontend-design`.
- test-engineer. Phần web local dùng `webapp-testing`: mẫu Quyết định, bấm một cảnh báo có đoạn, sửa một từ, thấy analyze chạy lại, hoàn tác, tải file. Desktop 1366×768: `documentElement` không cuộn, ô sửa không có overflow auto. Mobile chỉ cần không tràn ngang.
- security-auditor vì có upload và chữ người dùng. Việc cần thấy: không log `text`, không URL ra ngoài, 400 không echo câu văn bản, trần 15 MB và trần JSON.
- verifier chạy `cd backend && python3 -m pytest -q`, `cd frontend && npx tsc --noEmit`, `cd frontend && npm run build`.
- devops viết một dòng ghi chú phát hành khi có PR mã: người dùng sửa được chữ trên tờ đang xem. PR tài liệu này không có thay đổi người dùng thấy trong ứng dụng.

## Self-review

- Sửa run, route, địa chỉ, ô sửa, phân tích lại, hoàn tác, tải về: task 1, 2, 3, 5, 6.
- Ba route cũ: task 2 không sửa hàm, và có test hợp đồng.
- Nhảy analyze: task 6 bước 1. Nhảy normalize: task 3. Chưa vẽ hàng normalize, đúng câu hỏi 7.
- Đoạn cắt trang: task 5.
- Khung 100dvh: task 5 cấm đụng các scroller đã khóa, ngoài cỡ chữ ô sửa.
- Không có bước "xử lý edge case" trống. Chữ từ chối tab nằm ở `EditRejected`.
