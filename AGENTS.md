# AGENTS.md — vanban-checker

Công cụ kiểm tra và tự sửa thể thức văn bản hành chính (.docx) theo quy chuẩn
Nghị định 30/2020/NĐ-CP và Thông tư 183/2020/TT-BQP.

## Dự án
- `backend/` — Python, FastAPI, python-docx. Mã nguồn trong `backend/app/`:
  `engine/` (analyzer, fixer, models), `standards/` (nd30_2020, bqp, base). Test: `backend/tests/` (pytest).
- `frontend/` — Next.js 15, React 19, TypeScript, Tailwind. Chạy ở cổng 3000. Backend cho phép CORS từ localhost:3000.
- Chạy test backend: `cd backend && python3 -m pytest -q` (cài `pip install -r requirements.txt` trong venv trước).
- Build frontend: `cd frontend && npm run build`.

## Quy tắc nghiệp vụ
- Mọi thông số thể thức (lề, cỡ chữ, khổ giấy...) nằm trong `backend/app/standards/`, mỗi thông số ghi rõ điều khoản/phụ lục nguồn. Không hard-code trong engine.
- Sửa quy chuẩn hay thêm quy chuẩn mới phải kèm test, và test phải trích đúng giá trị theo văn bản pháp luật.
- Không làm mất nội dung văn bản của người dùng: fixer chỉ đổi định dạng, không đổi chữ.
- File người dùng tải lên không được ghi log nội dung và không lưu lâu dài.

## Quy trình đa agent (bắt buộc cho việc không tầm thường)
Skill nằm ở `.agents/skills/`, subagent ở `.cursor/agents/`. Gọi skill theo tên, hoặc `/ten-skill`.

Vai trò:
| Vai trò | Làm gì | Skill / subagent |
|---|---|---|
| Orchestrator (agent chính) | Giữ ngữ cảnh, chia việc, quyết định, không tự viết nhiều code | `using-superpowers`, `subagent-driven-development`, `dispatching-parallel-agents` |
| Planner | Làm rõ yêu cầu, viết spec và kế hoạch task nhỏ | `brainstorming`, `spec-driven-development`, `writing-plans` (subagent `plan`/`explore` để đọc code) |
| Implementer | Làm đúng 1 task, TDD, commit nhỏ | `test-driven-development`, `incremental-implementation`, `using-git-worktrees` |
| Reviewer | Review độc lập (không phải implementer) | `requesting-code-review`, `code-review-and-quality`, subagent `code-reviewer`, `security-auditor`, `test-engineer` |
| Verifier | Chạy lệnh thật, xác nhận bằng output | `verification-before-completion` |

Vòng lặp: **brainstorm → spec → plan → (implement → review → fix) cho từng task → verify → finish**.
1. Việc mới hoặc thay đổi lớn: `brainstorming`, rồi lưu spec và plan vào `docs/specs/` và `docs/plans/` trước khi code.
2. Mỗi task do một subagent mới thực hiện, nhận đủ ngữ cảnh trong prompt (subagent không thấy hội thoại trước). Các task độc lập thì chạy song song, task sửa cùng file thì chạy tuần tự hoặc dùng git worktree riêng.
3. Mỗi task phải qua review của agent khác. Lỗi mức Critical/Important phải sửa rồi review lại.
4. Bug: dùng `systematic-debugging` (tìm nguyên nhân gốc trước khi sửa), viết test tái hiện lỗi trước.
5. Kết thúc: `verification-before-completion`, rồi `finishing-a-development-branch`. Không nói "xong" khi chưa chạy test và build.

Quy tắc chung:
- Test trước, code sau (red → green → refactor). Task chưa có test chạy qua thì chưa xong.
- Commit nhỏ, một ý một commit, message nêu rõ lý do. Làm việc trên nhánh `feat/...` hoặc `fix/...`, không commit thẳng vào `main`. Không push, không merge khi chưa được người dùng cho phép.
- Không đưa secret, token, `.env`, file văn bản thật của người dùng vào repo hoặc log.
- Chỉ sửa trong phạm vi task. Thấy việc ngoài phạm vi thì ghi lại, không tự làm.
- Không thêm thư viện mới khi chưa nêu lý do. Ghim phiên bản trong `requirements.txt` / `package.json`.
- Trả lời người dùng bằng tiếng Việt. Code, tên biến, commit message viết tiếng Anh.

## Nguồn skill
Xem `.agents/SOURCES.md`.
