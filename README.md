# codex skills

This is a Codex CLI skill collection. Each subdirectory is a skill that Codex can recognize (`SKILL.md` plus optional `scripts/`, `references/`, and `agents/`). Trigger scenarios are defined in the `description` field of each `SKILL.md` frontmatter, and Codex loads skills automatically based on user intent.

Discover installed entrypoints with `rg --files -g SKILL.md`; each entrypoint owns its trigger metadata.

## Install To Claude / Antigravity

Mount all skills in this directory into `~/.claude/skills/` and `~/.gemini/antigravity-cli/skills/` using directory links (Windows junctions or POSIX symlinks). If `CLAUDE_CONFIG_DIR` is set, the Claude path changes to `$CLAUDE_CONFIG_DIR/skills/`.

**Linux / macOS**

```bash
~/.codex/skills/link.sh
```

**Windows**

```powershell
pwsh -File $HOME\.codex\skills\link.ps1
```

You can also run `link.sh` directly under Git Bash, MSYS, or Cygwin; it forwards automatically to `link.ps1`. Only skill directories are linked. Existing ordinary files and directories are preserved; installation fails instead of replacing them.

## Offline checks

```text
python tools/check.py
python -m unittest discover -s tests -v
python -m unittest discover -s plantuml -v
node --test firefox-browse/scripts/firefox.test.mjs
node --test cctv-h5e-download/scripts/worker_driver.test.mjs
```

Instruction inventory, measured ablations, and enforcement gaps: [audit report](audit-results/report.md).
