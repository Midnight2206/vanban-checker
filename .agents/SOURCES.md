# Nguồn skill / subagent (cài ngày 2026-12-04)
| Repo | Stars (04/12/2026) | Giấy phép | Phần đã cài | Commit |
|---|---|---|---|---|
| obra/superpowers | ~332k | MIT | 14 skill: brainstorming, writing-plans, executing-plans, subagent-driven-development, dispatching-parallel-agents, test-driven-development, systematic-debugging, requesting-code-review, receiving-code-review, verification-before-completion, finishing-a-development-branch, using-git-worktrees, using-superpowers, writing-skills (bỏ diagnosing-superpowers) | 22f0b46 |
| addyosmani/agent-skills | ~122k | MIT | 10 skill: spec-driven-development, incremental-implementation, code-review-and-quality, security-and-hardening, git-workflow-and-versioning, api-and-interface-design, documentation-and-adrs, context-engineering, ci-cd-and-automation, shipping-and-launch; 3 subagent: code-reviewer, test-engineer, security-auditor (trong .cursor/agents/) | 57d90c8 |
| anthropics/skills | ~204k | Apache-2.0 (từng skill có LICENSE riêng) | skill-creator | 6e83444 |

Bản gốc clone ở ~/grokbuild-skill-src. Cập nhật: `git -C ~/grokbuild-skill-src/<repo> pull`, rồi copy lại thư mục skill tương ứng.
Giấy phép: .agents/licenses/. `.grok/skills` và `.grok/agents` là symlink sang `.agents/skills` và `.cursor/agents` để Terminal UI cũng đọc được.
