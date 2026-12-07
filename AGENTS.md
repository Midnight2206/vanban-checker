# AGENTS.md — vanban-checker

Công cụ kiểm tra và tự sửa thể thức văn bản hành chính (.docx) theo quy chuẩn
Nghị định 30/2020/NĐ-CP và Thông tư 183/2020/TT-BQP.

## Dự án
- `backend/` — Python, FastAPI, Pydantic, python-docx. Mã nguồn trong `backend/app/`:
  `engine/` (analyzer, fixer, models), `standards/` (nd30_2020, bqp, base). Test: `backend/tests/` (pytest).
- `frontend/` — Next.js 15, React 19, TypeScript, Tailwind. Chạy ở cổng 3000. Backend cho phép CORS từ localhost:3000.
- Chạy test backend: `cd backend && python3 -m pytest -q` (cài `pip install -r requirements.txt` trong venv trước).
- Build frontend: `cd frontend && npm run build`.
- Chạy cả dự án: từ thư mục gốc, `docker compose up --build`. Mặc định frontend ở http://localhost:3000, API ở http://localhost:8000. Nếu hai cổng đó đã bị chiếm, đặt `FRONTEND_PORT`, `BACKEND_PORT` và `NEXT_PUBLIC_API_BASE` trong `.env` (xem `.env.example`), rồi build lại. `NEXT_PUBLIC_API_BASE` được gắn lúc build image frontend. Backend đọc `CORS_ORIGINS` khi khởi động; Compose gắn origin theo `FRONTEND_PORT`.

## Kiến trúc đã duyệt
Quyết định đầy đủ: `docs/decisions/0001-approved-technology-stack.md`. Rule luôn áp dụng: `.cursor/rules/approved-architecture.mdc`.

Code mới phải theo stack này. Phần đã có (engine kiểm tra .docx, UI TypeScript hiện tại) giữ nguyên cho đến khi task riêng đụng tới.

- Frontend: Next.js, TypeScript, Tailwind CSS, shadcn/ui, Zustand, TanStack Query. Giao tiếp với FastAPI qua API contract. Không nối PostgreSQL và không dùng Prisma.
- Backend chính: Python, FastAPI, Pydantic, kiến trúc theo domain. Business logic và ghi dữ liệu nghiệp vụ của app này vào PostgreSQL chỉ đi qua FastAPI, bằng SQLAlchemy 2.0. Migration schema đó do Alembic.
- Service chạy trên Node (process server riêng, khi có): TypeScript và Prisma cho dữ liệu của chính service đó. Prisma không được thêm vào FastAPI hay vào app Next.js.
- Hạ tầng: Docker, Docker Compose.
- Schema, migration và API contract của một thay đổi phải được review cùng nhau. Alembic và Prisma không sửa cùng một bảng.

## Quy tắc nghiệp vụ
- Mọi thông số thể thức (lề, cỡ chữ, khổ giấy...) nằm trong `backend/app/standards/`, mỗi thông số ghi rõ điều khoản/phụ lục nguồn. Không hard-code trong engine.
- Sửa quy chuẩn hay thêm quy chuẩn mới phải kèm test, và test phải trích đúng giá trị theo văn bản pháp luật.
- Không làm mất nội dung văn bản của người dùng: fixer chỉ đổi định dạng, không đổi chữ.
- File người dùng tải lên không được ghi log nội dung và không lưu lâu dài.

## Quy trình đa agent (bắt buộc cho việc không tầm thường)
Skill nằm ở `.agents/skills/`. Agent dùng chung nằm ở `~/.cursor/agents/` (`~/.grok/agents` là symlink tới đó). Bản trong `.cursor/agents/` của repo là bản sao cho Cloud Agents: sửa ở `~/.cursor/agents/` rồi chạy `scripts/sync-user-agents.sh`. Trên desktop, bản trong repo thắng bản tài khoản khi trùng tên, nên hai bản phải giống nhau sau mỗi lần sync. Gọi skill theo tên, hoặc `/ten-skill`.

Vai trò:
| Vai trò | Làm gì | Skill / subagent |
|---|---|---|
| Orchestrator (agent chính) | Giữ ngữ cảnh, chia việc, quyết định, không tự viết nhiều code | `using-superpowers`, `subagent-driven-development`, `dispatching-parallel-agents` |
| Planner | Làm rõ yêu cầu, viết spec và kế hoạch task nhỏ | `brainstorming`, `spec-driven-development`, `writing-plans`. Repo lớn thì gọi `explorer` trước khi lập plan |
| Implementer | Làm đúng 1 task, test trước, chỉ sửa file được giao | subagent `implementer` |
| Reviewer | Review độc lập, không phải agent vừa viết task | subagent `code-reviewer`, `security-auditor`, `test-engineer`. Task đụng giao diện thì thêm `ui-ux-agent` |
| Verifier | Chạy lệnh thật, dán output, không sửa file nguồn | subagent `verifier` |

Vòng lặp: **brainstorm → spec → plan → (implement → review → fix) cho từng task → verify → finish**.
1. Việc mới hoặc thay đổi lớn: `brainstorming`, rồi lưu spec và plan vào `docs/specs/` và `docs/plans/` trước khi code. Mỗi task trong plan khai báo "files được phép sửa".
2. Subagent nhận đường dẫn spec/plan và task ID, không nhận ngữ cảnh bằng cách kể lại hội thoại. Báo cáo của subagent tối đa khoảng 30 dòng kèm đường dẫn file.
3. Task độc lập chạy song song trên worktree hoặc nhánh riêng. Task giao nhau về file chạy tuần tự.
4. Mỗi task qua reviewer khác implementer. Chỉ Critical và Important chặn; Minor ghi lại. Tối đa 3 vòng review-sửa, quá thì dừng và hỏi người dùng.
5. `test-engineer` chỉ review độ phủ và test biên, không viết thay phần TDD của implementer. Task đụng giao diện web local thì đọc skill `webapp-testing`: mở trang thật, chụp màn hình, đọc console, không đoán. `ui-ux-agent` kiểm tra giao diện theo thứ tự `web-design-guidelines`, `accessibility-compliance`, rồi `ui-ux-pro-max`. Không đọc `frontend-design` trong cùng lượt review. `code-reviewer` chỉ áp `web-design-guidelines` khi diff đụng mã giao diện.
6. Bug: dùng `systematic-debugging` (tìm nguyên nhân gốc trước khi sửa), viết test tái hiện lỗi trước.
7. Kết thúc chỉ sau output thật của `verifier` (`verification-before-completion`, rồi `finishing-a-development-branch`). Không nói "xong" khi chưa có output đó.
8. Sau khi sửa mã của service đang chạy, agent chính rebuild đúng container đó, đọc log và health. Lỗi build hoặc runtime thì giao agent chuyên trách sửa (implementer cho mã, ui-ux-agent cho giao diện), rồi rebuild lại. `docker compose watch` rebuild image frontend khi `./frontend` đổi và image backend khi `./backend` đổi.

Quy tắc chung:
- Test trước, code sau (red → green → refactor). Task chưa có test chạy qua thì chưa xong.
- Commit nhỏ, một ý một commit, message nêu rõ lý do. Làm việc trên nhánh `feat/...` hoặc `fix/...`, không commit thẳng vào `main`. Không push, không merge khi chưa được người dùng cho phép.
- Không đưa secret, token, `.env`, file văn bản thật của người dùng vào repo hoặc log.
- Chỉ sửa trong phạm vi task. Thấy việc ngoài phạm vi thì ghi lại, không tự làm.
- Không thêm thư viện mới khi chưa nêu lý do. Ghim phiên bản trong `requirements.txt` / `package.json`.
- Trả lời người dùng bằng tiếng Việt. Code, tên biến, commit message viết tiếng Anh.

## Nguồn skill
Xem `.agents/SOURCES.md`.
