# AGENTS.md — vanban-checker

Công cụ kiểm tra và tự sửa thể thức văn bản hành chính (.docx) theo quy chuẩn
Nghị định 30/2020/NĐ-CP và Thông tư 68/2023/TT-BQP.

Chủ dự án: Khánh Trần.

## Dự án
- `backend/` — Python, FastAPI, Pydantic, python-docx. Mã nguồn trong `backend/app/`:
  `engine/` (analyzer, fixer, models), `standards/` (nd30_2020, bqp, base). Test: `backend/tests/` (pytest).
- `frontend/` — Next.js 15, React 19, TypeScript, Tailwind. Process Next lắng nghe cổng 3000. Backend cho phép CORS từ origin giao diện (mặc định Compose là localhost:4100; `next dev` vẫn là localhost:3000).
- Chạy test backend: `cd backend && python3 -m pytest -q` (cài `pip install -r requirements.txt` trong venv trước).
- Kiểm tra kiểu frontend: `cd frontend && npx tsc --noEmit` (TypeScript đã nằm trong devDependencies; `tsconfig.json` đặt `noEmit`).
- Build frontend: `cd frontend && npm run build`.
- Frontend không có script `lint` và không có ESLint. Không thêm linter trừ khi một task nêu lý do và ghim version.
- Chạy cả dự án: từ thư mục gốc, `docker compose up --build`. Giao diện ở http://localhost:4100 (proxy `edge`), API ở http://localhost:4101. Collabora không mở cổng 9980; trình duyệt tải `/browser`, `/hosting`, `/cool` qua cổng 4100. Không xuất 3000, 8000, 8080, 9980 trên host. Đổi cổng trong dải 4100–4109 bằng `FRONTEND_PORT`, `BACKEND_PORT`, `NEXT_PUBLIC_API_BASE`, `EDITOR_PUBLIC_ORIGIN` và `COLLABORA_SERVER_NAME` trong `.env` (xem `.env.example`), rồi build lại. `NEXT_PUBLIC_API_BASE` được gắn lúc build image frontend. Backend đọc `CORS_ORIGINS` khi khởi động; Compose gắn origin theo `FRONTEND_PORT`.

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

## Sở thích của chủ dự án
Rule luôn áp dụng: `.cursor/rules/owner-preferences.mdc`.

- Task giao diện chỉ sửa lớp hiển thị. Không sửa logic nghiệp vụ, API hay backend trong task đó. `designer` chọn hướng nhìn và viết spec thiết kế ngắn. `frontend-engineer` sửa giao diện theo spec đó. `ui-ux-agent` chỉ review, không sửa.
- Giao diện đơn giản, gọn. Không thêm đoạn văn giải thích. Chỉ hiện chữ khi là lỗi, trạng thái rỗng, hoặc cảnh báo quan trọng.
- Làm desktop trước. Văn bản được sửa chủ yếu trên máy tính. Mobile chỉ cần dùng được, không vỡ.
- Không commit `.env`, token, hay secret. `.gitignore` đã chặn `.env` và `.env.*`, và vẫn giữ `.env.example`.

## Quy trình đa agent (bắt buộc cho việc không tầm thường)
Skill nằm ở `.agents/skills/` (khoảng 53 skill; nguồn trong `.agents/SOURCES.md`). `.grok/skills` là symlink tới thư mục đó.

Agent dùng chung trên máy Khánh nằm ở `~/.cursor/agents/` (`~/.grok/agents` là symlink tới đó). Bản trong `.cursor/agents/` của repo là bản sao cho Cloud Agents. `.grok/agents` trong repo là symlink tới `.cursor/agents/`, nên không có bản agent thứ hai trong repo. Sửa nguồn ở `~/.cursor/agents/` rồi chạy `scripts/sync-user-agents.sh`. Script chỉ copy từ home sang repo và tự chèn dòng comment HTML; khi copy file mới sang home thì bỏ dòng comment đó. Trên desktop, bản trong repo thắng bản tài khoản khi trùng tên, nên hai bản phải giống nhau sau mỗi lần sync. Môi trường không có `~/.cursor/agents/` thì sửa bản repo, rồi copy sang home và chạy script khi có máy đó. Gọi skill theo tên, hoặc `/ten-skill`.

Không tạo thêm bản của vai đã có: `code-reviewer`, `test-engineer`, `security-auditor`, `implementer`, `explorer`, `ui-ux-agent`, `verifier`, `designer`.

Pipeline: **plan → implement → code review → test → security review → release notes**.

Việc giao diện, theo thứ tự: **designer → frontend-engineer → code-reviewer → ui-ux-agent → verifier**.

Vai trò:
| Vai trò | Làm gì | Skill / subagent |
|---|---|---|
| Orchestrator (agent chính) | Giữ ngữ cảnh, chia việc, quyết định, không tự viết nhiều code | `using-superpowers`, `subagent-driven-development`, `dispatching-parallel-agents` |
| Planner | Làm rõ yêu cầu, viết spec và plan. Không triển khai | subagent `planner`. Skill `brainstorming`, `spec-driven-development`, `writing-plans`. Repo lớn thì gọi `explorer` trước |
| Implementer | Làm đúng 1 task logic hoặc backend, test trước, chỉ sửa file được giao | subagent `implementer` |
| Designer | Hướng nhìn và spec thiết kế ngắn. Không sửa mã ứng dụng | subagent `designer`. Skill `frontend-design`, `ui-ux-pro-max`, `web-design-guidelines`, `accessibility-compliance` |
| Frontend engineer | Chỉ sửa giao diện theo spec của designer. Không đụng logic nghiệp vụ, API, backend | subagent `frontend-engineer`. Bố cục desktop trước. Skill `ui-ux-pro-max` |
| Devops / phát hành | CI, Docker, Compose, ghi chú phát hành. Không đổi hành vi ứng dụng | subagent `devops`. Skill `ci-cd-and-automation`, `deployment-patterns`, `shipping-and-launch` |
| Code review | Review diff độc lập, không phải agent vừa viết task | subagent `code-reviewer` |
| Test review | Review độ phủ và test biên, không viết thay TDD | subagent `test-engineer` |
| Security review | Review bề mặt nhạy cảm (upload, secret, CORS, dữ liệu người dùng, SQL, lệnh hệ thống) | subagent `security-auditor` |
| UI review | Review giao diện khi diff đụng layout, chữ, màu, responsive, accessibility | subagent `ui-ux-agent` |
| Verifier | Chạy lệnh thật, dán output, không sửa file nguồn | subagent `verifier` |

### Cách Khánh giao việc
1. Nói kết quả cần có, phạm vi, và file hoặc vùng được phép sửa.
2. Việc không nhỏ: planner viết spec vào `docs/specs/` và plan vào `docs/plans/` trước khi code. Mỗi task khai báo "files được phép sửa".
3. Orchestrator giao đường dẫn spec/plan và task ID, không kể lại hội thoại. Logic và backend giao `implementer`. Giao diện giao `designer` rồi `frontend-engineer`. CI, Docker, ghi chú phát hành giao `devops`.
4. Xong implement thì theo pipeline bên dưới. Không merge khi Khánh chưa đồng ý.

### Pipeline
1. **Plan.** Planner (và `explorer` nếu repo cần khảo sát). Không code trong bước này.
2. **Implement.** Đúng một vai, đúng file được phép. Test trước, code sau (red → green → refactor) khi task đụng hành vi đã có test. Task độc lập chạy song song trên worktree hoặc nhánh riêng. Task giao nhau về file chạy tuần tự. Việc giao diện: `designer` chốt hướng nhìn và spec ngắn trước; `frontend-engineer` chỉ sửa lớp hiển thị theo spec đó.
3. **Code review.** `code-reviewer`, không phải agent vừa viết. Chỉ Critical và Important chặn; Minor ghi lại. Tối đa 3 vòng review-sửa, quá thì dừng và hỏi Khánh. Diff đụng mã giao diện thì `code-reviewer` đọc `web-design-guidelines`, và `ui-ux-agent` review trước `verifier` theo thứ tự `web-design-guidelines`, `accessibility-compliance`, rồi `ui-ux-pro-max`. Không đọc `frontend-design`.
4. **Test.** `test-engineer` review độ phủ và test biên, không viết thay TDD. Task đụng giao diện web local thì đọc skill `webapp-testing`: mở trang thật, chụp màn hình, đọc console. Sau đó `verifier` chạy lệnh ở mục "Check trước khi merge".
5. **Security review.** `security-auditor` khi diff đụng upload, secret, CORS, dữ liệu người dùng, SQL, hoặc lệnh hệ thống. Diff thường không có bề mặt đó thì code-reviewer ghi là không cần gọi thêm.
6. **Release notes.** `devops` viết mục "Ghi chú phát hành" trong mô tả PR, tiếng Việt. Không có thay đổi người dùng thấy trong ứng dụng thì ghi một dòng nói rõ điều đó.

Báo cáo của subagent tối đa khoảng 30 dòng kèm đường dẫn file. Kết thúc chỉ sau output thật của `verifier` (`verification-before-completion`, rồi `finishing-a-development-branch`). Không nói "xong" khi chưa có output đó.

Bug: dùng `systematic-debugging` (tìm nguyên nhân gốc trước khi sửa), viết test tái hiện lỗi trước.

Sau khi sửa mã của service đang chạy, agent chính rebuild đúng container đó, đọc log và health. Lỗi build hoặc runtime thì giao agent chuyên trách sửa (implementer cho mã, frontend-engineer hoặc ui-ux-agent cho giao diện), rồi rebuild lại. `docker compose watch` rebuild image frontend khi `./frontend` đổi và image backend khi `./backend` đổi.

### Định nghĩa xong
Một việc xong khi tất cả mục dưới đây đúng:

- Đúng spec hoặc plan, và chỉ sửa file task cho phép.
- Hành vi ứng dụng ngoài phạm vi task giữ nguyên. Fixer vẫn chỉ đổi định dạng, không đổi chữ.
- Đã đi hết pipeline: plan (nếu việc không nhỏ), implement, code review, test review, security review khi có bề mặt nhạy cảm, ghi chú phát hành.
- Diff giao diện đã đi `designer` → `frontend-engineer` → `code-reviewer` → `ui-ux-agent` → `verifier`. Task giao diện không sửa logic nghiệp vụ.
- `verifier` đã chạy và dán output: pytest backend xanh, `npx tsc --noEmit` xanh, `npm run build` xanh.
- CI của pull request xanh.
- Không có `.env`, token, secret, hay nội dung văn bản thật của người dùng trong commit hoặc log.
- Commit nhỏ, một ý một commit, message tiếng Anh. PR tiếng Việt, nhắm nhánh nền đang làm.
- Khánh đã đồng ý thì mới merge.

### Nhánh và pull request
- Nhánh `feat/…` hoặc `fix/…`. Không commit thẳng vào `main` hay vào nhánh nền.
- Nhánh nền đang làm là `feat/docker-compose` (`main` chỉ có commit khởi tạo). PR nhằm nhánh đó cho đến khi nó vào `main`.
- Một ý một commit. Message tiếng Anh, nói lý do.
- Tiêu đề và mô tả PR viết tiếng Việt.
- Không push và không merge khi Khánh chưa đồng ý.

### Check trước khi merge
- Backend: `cd backend && python3 -m pytest -q`.
- Frontend kiểu: `cd frontend && npx tsc --noEmit`.
- Frontend build: `cd frontend && npm run build`.
- Không có lệnh lint riêng. `npm run build` đã gồm bước kiểm tra kiểu của Next.js. Thiếu ESLint là có chủ đích, không thêm thư viện cho đủ một job lint.
- Workflow `.github/workflows/ci.yml` phải xanh trên PR.

### Ai review việc gì
- Mọi diff mã: `code-reviewer`.
- Diff có test hoặc đổi hành vi: `test-engineer`, rồi `verifier` chạy pytest, tsc và build.
- Upload, secret, CORS, dữ liệu người dùng, SQL, lệnh hệ thống: thêm `security-auditor`.
- Layout, chữ, màu, responsive, accessibility: `designer` rồi `frontend-engineer`, sau đó `code-reviewer`, `ui-ux-agent`, và `verifier`. Người sửa giao diện là `frontend-engineer`. `designer` không sửa mã. `ui-ux-agent` không sửa mã.

Quy tắc chung:
- Test trước, code sau (red → green → refactor). Task chưa có test chạy qua thì chưa xong khi task đó đụng hành vi đã có test.
- Chỉ sửa trong phạm vi task. Thấy việc ngoài phạm vi thì ghi lại, không tự làm.
- Không thêm thư viện mới khi chưa nêu lý do. Ghim phiên bản trong `requirements.txt` / `package.json`.
- Trả lời người dùng bằng tiếng Việt. Code, tên biến, commit message viết tiếng Anh.

## Nguồn skill
Xem `.agents/SOURCES.md`.
