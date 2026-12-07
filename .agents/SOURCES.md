# Nguồn skill / subagent (cài ngày 2026-12-04)
| Repo | Stars (04/12/2026) | Giấy phép | Phần đã cài | Commit |
|---|---|---|---|---|
| obra/superpowers | ~332k | MIT | 14 skill: brainstorming, writing-plans, executing-plans, subagent-driven-development, dispatching-parallel-agents, test-driven-development, systematic-debugging, requesting-code-review, receiving-code-review, verification-before-completion, finishing-a-development-branch, using-git-worktrees, using-superpowers, writing-skills (bỏ diagnosing-superpowers) | 22f0b46 |
| addyosmani/agent-skills | ~122k | MIT | 10 skill: spec-driven-development, incremental-implementation, code-review-and-quality, security-and-hardening, git-workflow-and-versioning, api-and-interface-design, documentation-and-adrs, context-engineering, ci-cd-and-automation, shipping-and-launch; 3 subagent: code-reviewer, test-engineer, security-auditor (trong .cursor/agents/) | 57d90c8 |
| anthropics/skills | ~204k | Apache-2.0 (từng skill có LICENSE riêng) | skill-creator. `webapp-testing` đã có, khớp bản clone local, gắn vào `test-engineer` | 6e83444 |
| vercel-labs/agent-skills | — | README ghi MIT, repo không có file LICENSE ở commit này | skill `web-design-guidelines` v1.1.0. Gắn vào `ui-ux-agent`. `code-reviewer` chỉ dùng khi diff đụng mã giao diện | 5a37a63 |
| wshobson/agents | — | MIT | skill `accessibility-compliance` (plugin ui-design). Gắn vào `ui-ux-agent`. Không kèm runner axe; skill chỉ nêu axe DevTools | e66c24f |
| quanluong-app (máy local) | — | bản cài ui-ux-pro-max v2.15.0 | skill `ui-ux-pro-max` (copy nguyên, không sửa). Agent `ui-ux-agent` phải đọc skill này trước khi nhận xét | aabf257 |
| quanluong-app (máy local) | — | skill nội bộ của repo đó | 25 skill khớp stack vanban-checker. Frontend: next-app-router, zustand-app-state, tanstack-react-query, react-project-structure, react-http-client, react-api-layer, react-data-layer, react-form-handling, react-error-handling, react-loading-empty-states, react-patterns, react-performance, react-shadcn-ui, react-tailwind, react-ui-system, react-responsive-system, ui-styling, frontend-design, mobile-first. Backend/hạ tầng: python-patterns, python-testing, database-migrations, prisma-patterns, deployment-patterns, webapp-testing | 9a4dd2d |

Bản gốc clone ở ~/grokbuild-skill-src. Cập nhật skill upstream: `git -C ~/grokbuild-skill-src/<repo> pull`, rồi copy lại thư mục skill tương ứng. Skill quân lương lấy từ `/Users/midnight/quanluong-app` tại commit `9a4dd2d` (`.cursor/skills` và `quanluong-app-ui/codex-skills`).
Giấy phép: .agents/licenses/. `.grok/skills` và `.grok/agents` là symlink sang `.agents/skills` và `.cursor/agents` để Terminal UI cũng đọc được.

Hướng thiết kế chỉ `ui-ux-pro-max`. `frontend-design` vẫn nằm trong thư mục skill từ lần cài quân lương, không gắn vào agent, để tránh hai hướng thiết kế mâu thuẫn.

Khi một skill quân lương lệch với `AGENTS.md`, làm theo `AGENTS.md`. Các skill đó còn mô tả repo quân lương: Express, JavaScript, MariaDB, Prisma làm ORM chính, hai app Next, cổng 3000/8080. App này dùng FastAPI + SQLAlchemy + Alembic + PostgreSQL, TypeScript, và Prisma chỉ cho service Node riêng. Không cài bộ `backend-*` của quân lương vì bộ đó khóa Express + MariaDB. Không cài skill nghiệp vụ quân lương (sổ sách, mức ăn, Redis, MySQL).
