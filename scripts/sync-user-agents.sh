#!/usr/bin/env bash
# One-way sync: ~/.cursor/agents/*.md -> <repo>/.cursor/agents/*.md
# Edit the source files, then run this script. Do not edit the repo copies.
set -euo pipefail

src="${HOME}/.cursor/agents"
repo_root="$(cd "$(dirname "$0")/.." && pwd)"
dest="${repo_root}/.cursor/agents"
notice='<!-- Bản sao để Cloud Agents dùng. Sửa nguồn ở ~/.cursor/agents/ rồi chạy scripts/sync-user-agents.sh. Không sửa file này trực tiếp. -->'

if [[ ! -d "$src" ]]; then
  echo "Missing source directory: $src" >&2
  exit 1
fi

mkdir -p "$dest"
copied=0

for file in "$src"/*.md; do
  [[ -f "$file" ]] || continue
  base="$(basename "$file")"
  python3 - "$file" "$dest/$base" "$notice" <<'PY'
import pathlib, sys
source, target, notice = sys.argv[1:]
text = pathlib.Path(source).read_text()
lines = text.splitlines(keepends=True)
if not lines or not lines[0].startswith("---"):
    raise SystemExit(f"{source} does not start with frontmatter")
end = None
for index, line in enumerate(lines[1:], start=1):
    if line.strip() == "---":
        end = index
        break
if end is None:
    raise SystemExit(f"{source} has no closing frontmatter")
body = "".join(lines[end + 1 :])
if body.startswith("\n"):
    body = body[1:]
out = "".join(lines[: end + 1 ]) + "\n" + notice + "\n\n" + body
pathlib.Path(target).write_text(out)
PY
  copied=$((copied + 1))
  echo "synced $base"
done

echo "synced $copied file(s) to $dest"
