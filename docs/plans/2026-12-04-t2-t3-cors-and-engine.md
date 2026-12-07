# T2 và T3 — CORS theo môi trường, chữ nội dung sau fixer

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Thêm hai test độc lập: HTTP chứng minh app nhận origin từ `CORS_ORIGINS` sau khi khởi tạo, và fixer giữ nguyên câu nội dung không thuộc ngày/khoảng trắng/quốc hiệu.

**Architecture:** Không sửa mã sản phẩm. T2 reload `app.main` sau khi đặt biến, vì middleware gắn `allow_origins=cors_origins()` lúc import. T3 dựng một docx khổ Letter, sửa bằng fixer, rồi so chữ câu nội dung và hết lỗi `page_size`.

**Tech Stack:** pytest, FastAPI `TestClient`, python-docx. Máy host không có pytest; chạy trong image `vanban-checker-backend`.

**Spec:** Yêu cầu người dùng 2026-12-04. Không có file spec riêng. Plan này là nguồn yêu cầu.

## Global Constraints

- Chỉ sửa file được phép của đúng task. Cần file khác thì dừng, không tự sửa.
- Không thêm thư viện. Không commit vào `main`. Không push, không merge.
- Commit một lần trên nhánh của task, chỉ file được phép, khi task ghi "Commit: có".
- Fixer không được đổi chữ nội dung người dùng ngoài các sửa thể thức đã có (ngày, khoảng trắng, quốc hiệu).
- Không ghi log nội dung văn bản người dùng.
- Code và commit message viết tiếng Anh.

## Review Focus

- Reload `app.main` làm test sau dùng nhầm app đã gắn origin tùy biến. Dọn bằng `monkeypatch.undo()` rồi reload lại trong `finally`.
- Câu nội dung tình cờ khớp `DATE_PATTERN` hoặc khoảng trắng kép thì fixer được phép đổi chữ. Câu trong T3 không có các mẫu đó.
- Origin `http://localhost:4100` không nằm trong mặc định. Assert đúng origin này, không chỉ assert có header.

---

### Task T2: HTTP nhận origin từ CORS_ORIGINS

**Files được phép sửa:**
- `backend/tests/test_cors.py`

**Không được sửa:** `backend/app/main.py` và mọi file khác.

**Interfaces:**
- Consumes: `cors_origins()` và `app` trong `app.main`. Middleware đọc env lúc tạo app.
- Produces: test `test_http_app_uses_cors_origins_set_before_import`.

- [ ] **Step 1: Viết test**

Giữ hai test hiện có. Thêm:

```python
def test_http_app_uses_cors_origins_set_before_import(monkeypatch):
    origin = "http://localhost:4100"
    monkeypatch.setenv("CORS_ORIGINS", origin)
    import importlib
    import app.main as main

    importlib.reload(main)
    try:
        client = TestClient(main.app)
        response = client.get("/health", headers={"Origin": origin})
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == origin
    finally:
        monkeypatch.undo()
        importlib.reload(main)
```

- [ ] **Step 2: Chạy test**

Từ thư mục backend của worktree task này:

```bash
docker run --rm --user root -v "$PWD:/src" -w /src vanban-checker-backend python -m pytest -q tests/test_cors.py
```

Kỳ vọng: PASS, gồm test mới và hai test cũ. Nếu fail vì thiếu `cors_origins` trong bản `app.main` của worktree, dừng. Không sửa `main.py`.

- [ ] **Step 3: Commit**

Commit: có. Một commit, chỉ `backend/tests/test_cors.py`, trên nhánh `feat/t2-cors-http`.

```bash
git add backend/tests/test_cors.py
git commit -m "test: prove HTTP app reads CORS_ORIGINS after init"
```

Không push, không merge.

### Task T3: Fixer giữ câu nội dung

**Lý do:** `test_analyze_detects_and_fixer_resolves_issues` chỉ kiểm rule id biến mất. Câu mẫu đó bị fixer đổi chữ (quốc hiệu, ngày, khoảng trắng), nên suite chưa chứng minh câu nội dung bình thường còn nguyên. Quy tắc dự án: fixer chỉ đổi định dạng, không đổi chữ ngoài các mẫu đó.

**Files được phép sửa:**
- `backend/tests/test_engine.py`

**Không được sửa:** `backend/app/engine/` và mọi file khác.

**Interfaces:**
- Consumes: `fix_docx_bytes`, `analyze_docx_bytes`, `get_standard("nd30_2020")`.
- Produces: test `test_fixer_keeps_body_wording_while_fixing_page`.

- [ ] **Step 1: Viết test**

Giữ test hiện có. Thêm (dùng `Document`, `Mm`, `Pt`, `BytesIO` đã import trong file):

```python
def test_fixer_keeps_body_wording_while_fixing_page():
    standard = get_standard("nd30_2020")
    body = "Cơ quan hoàn thành báo cáo quý I theo đúng tiến độ được giao."
    doc = Document()
    section = doc.sections[0]
    section.page_width = Mm(215.9)
    section.page_height = Mm(279.4)
    paragraph = doc.add_paragraph(body)
    paragraph.runs[0].font.name = "Arial"
    paragraph.runs[0].font.size = Pt(11)
    buf = BytesIO()
    doc.save(buf)

    fixed = fix_docx_bytes(buf.getvalue(), standard)
    after_doc = Document(BytesIO(fixed))
    assert any(paragraph.text == body for paragraph in after_doc.paragraphs)

    after = analyze_docx_bytes(fixed, "giu-chu.docx", standard)
    assert "page_size" not in {issue.rule_id for issue in after.issues}
```

- [ ] **Step 2: Chạy test**

Từ thư mục backend của worktree task này:

```bash
docker run --rm --user root -v "$PWD:/src" -w /src vanban-checker-backend python -m pytest -q tests/test_engine.py
```

Kỳ vọng: PASS. Nếu fail, dừng. Không sửa engine.

- [ ] **Step 3: Commit**

Commit: có. Một commit, chỉ `backend/tests/test_engine.py`, trên nhánh `feat/t3-engine-wording`.

```bash
git add backend/tests/test_engine.py
git commit -m "test: keep body wording when fixer corrects page size"
```

Không push, không merge.

## Tiêu chí chấp nhận

- T2 và T3 chỉ đụng đúng một file được phép của task đó.
- Pytest của file đó trong image `vanban-checker-backend` thoát 0.
- Hai task chạy ở hai git worktree, hai nhánh `feat/t2-cors-http` và `feat/t3-engine-wording`.
