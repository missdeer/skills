#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

case "$(uname -s)" in
MINGW* | MSYS* | CYGWIN*)
  if command -v pwsh >/dev/null 2>&1; then
    PS=pwsh
  else
    PS=powershell
  fi
  exec "$PS" -NoProfile -ExecutionPolicy Bypass -File "$(cygpath -w "$SCRIPT_DIR/link.ps1" 2>/dev/null || echo "$SCRIPT_DIR/link.ps1")"
  ;;
esac

SRC_DIR="$SCRIPT_DIR"
AGENTS_DIR="${HOME}/.agents/skills"
if [ -n "${CLAUDE_CONFIG_DIR:-}" ]; then
  CLAUDE_DIR="${CLAUDE_CONFIG_DIR}/skills"
else
  CLAUDE_DIR="${HOME}/.claude/skills"
fi
GEMINI_DIR="${HOME}/.gemini/antigravity-cli/skills"

make_link() {
  local src="$1" dst="$2"
  if [ -L "$dst" ]; then
    rm -- "$dst"
  elif [ -e "$dst" ]; then
    printf 'Refusing to replace non-link destination: %s\n' "$dst" >&2
    return 1
  fi
  ln -s "$src" "$dst"
  echo "linked: $dst -> $src"
}

mkdir -p "$CLAUDE_DIR" "$GEMINI_DIR" "$AGENTS_DIR"

for skill in "$SRC_DIR"/*/; do
  [ -f "$skill/SKILL.md" ] || continue
  name="$(basename "$skill")"
  src="${skill%/}"
  make_link "$src" "$AGENTS_DIR/$name"
  make_link "$src" "$CLAUDE_DIR/$name"
  make_link "$src" "$GEMINI_DIR/$name"
done
