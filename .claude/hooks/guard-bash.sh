#!/usr/bin/env bash
# PreToolUse hook for Bash: second line of defence next to the deny rules in settings.json.
# Deny rules match command prefixes only, so this script also catches dangerous commands
# inside pipelines or chains (e.g. "cd x && rm -rf y", "cat .env").
# Exit code 2 blocks the command and shows the reason to the agent.

set -u

cmd="$(python3 -c 'import json,sys; print(json.load(sys.stdin).get("tool_input",{}).get("command",""))' 2>/dev/null)"
[ -z "$cmd" ] && exit 0

block() {
  echo "Blocked by .claude/hooks/guard-bash.sh: $1" >&2
  echo "If this is really needed, ask the user to run it themselves." >&2
  exit 2
}

re() { printf '%s' "$cmd" | grep -Eq -- "$1"; }

re '(^|[;&|[:space:]])rm[[:space:]]+(-[a-zA-Z]*r[a-zA-Z]*f|-[a-zA-Z]*f[a-zA-Z]*r|-r[[:space:]]+-f|-f[[:space:]]+-r|--recursive)' \
  && block "recursive delete (rm -rf)"
re 'git[[:space:]]+push.*(--force|[[:space:]]-f([[:space:]]|$)|--force-with-lease)' && block "force push"
re 'git[[:space:]]+push[[:space:]]+[^;&|]*[[:space:]](origin[[:space:]]+)?main([[:space:]]|$)' && block "direct push to main"
re 'git[[:space:]]+reset[[:space:]]+--hard' && block "git reset --hard"
re 'git[[:space:]]+clean[[:space:]]+-[a-zA-Z]*f' && block "git clean -f"
re '(^|[;&|[:space:]])sudo[[:space:]]' && block "sudo"
re '(curl|wget)[^|]*\|[[:space:]]*(ba|z)?sh' && block "piping a download into a shell"
re 'docker([[:space:]]+compose|-compose)[[:space:]]+down[[:space:]]+.*-v' && block "deleting docker volumes (database data)"
re 'docker[[:space:]]+volume[[:space:]]+(rm|prune)' && block "deleting docker volumes"
re '(DROP[[:space:]]+(DATABASE|TABLE)|flush[[:space:]]+--no-input|manage\.py[[:space:]]+flush)' && block "dropping or flushing the database"
re '(^|[[:space:]/"'"'"'=])\.env(\.[a-zA-Z]+)?([[:space:]"'"'"';|&)]|$)' && block "access to .env files"
re '\.(pem|key)([[:space:]"'"'"';|&)]|$)|id_rsa|id_ed25519|\.ssh/' && block "access to private keys"

exit 0
