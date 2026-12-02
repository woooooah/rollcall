#!/usr/bin/env bash
# PostToolUse hook: lint (and auto-fix) the file the agent just edited.
# - frontend/**/*.js|jsx -> ESLint --fix
# - backend/**/*.py      -> Ruff check --fix (import sorting, simple fixes)
# Remaining problems are reported back to the agent (exit code 2 + stderr) so it fixes them.

set -u

input="$(cat)"
file="$(printf '%s' "$input" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("tool_input",{}).get("file_path",""))' 2>/dev/null)"

[ -z "$file" ] && exit 0
[ -f "$file" ] || exit 0

root="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"

case "$file" in
  "$root"/frontend/*.js|"$root"/frontend/*.jsx)
    case "$file" in */node_modules/*|*/dist/*|*/coverage/*) exit 0 ;; esac
    eslint="$root/frontend/node_modules/.bin/eslint"
    if [ ! -x "$eslint" ]; then
      echo "lint hook: ESLint not installed, run 'cd frontend && npm ci'." >&2
      exit 0
    fi
    out="$(cd "$root/frontend" && "$eslint" --fix "$file" 2>&1)" || {
      echo "ESLint found problems in $file:" >&2
      echo "$out" >&2
      exit 2
    }
    ;;
  "$root"/backend/*.py)
    case "$file" in */migrations/*|*/.venv/*) exit 0 ;; esac
    if [ -x "$root/backend/.venv/bin/ruff" ]; then
      ruff="$root/backend/.venv/bin/ruff"
    elif command -v ruff >/dev/null 2>&1; then
      ruff="ruff"
    else
      echo "lint hook: Ruff not installed, run the backend install command from AGENTS.md." >&2
      exit 0
    fi
    out="$(cd "$root/backend" && "$ruff" check --fix "$file" 2>&1)" || {
      echo "Ruff found problems in $file:" >&2
      echo "$out" >&2
      exit 2
    }
    ;;
esac

exit 0
