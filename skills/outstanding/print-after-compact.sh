#!/bin/sh
# SessionStart hook (matcher: compact). Prints this session's outstanding file, so its
# notes are back in Claude's context after a compaction. Reads one file, writes nothing.
# Claude Code passes the hook a JSON object with the session id on stdin.
id=$(tr -d '\n' | sed -n 's/.*"session_id"[[:space:]]*:[[:space:]]*"\([0-9A-Za-z-]\{8\}\)[0-9A-Za-z-]*".*/\1/p')
[ -n "$id" ] || exit 0

# The file is in the project root; a session in a worktree below it finds it by walking up.
dir=${CLAUDE_PROJECT_DIR:-$PWD}
while :; do
  file="${dir%/}/.claude/OUTSTANDING-$id.md"
  [ -f "$file" ] && break
  case $dir in /|.|'') exit 0 ;; esac
  dir=$(dirname "$dir")
done

# Claude Code cuts long hook output, so a big file is named instead of printed.
if [ "$(wc -c < "$file")" -gt 9000 ]; then
  echo "The context was compacted. Read this session's outstanding file, including Claude's notes, before the next action: $file"
else
  echo "The context was compacted. This is this session's outstanding file, including Claude's notes ($file):"
  echo
  cat "$file"
fi
