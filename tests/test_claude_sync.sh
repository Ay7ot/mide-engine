#!/usr/bin/env bash
# Tests for the Claude Code adapter (adapters/claude) and its guard hook.
# Hermetic: HOME points at a temp dir, no network, no real Claude config touched.
# Run: bash tests/test_claude_sync.sh
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENG="$REPO_ROOT/scripts/mide"
GUARD="$REPO_ROOT/adapters/claude/hooks/mide_guard.py"

pass=0
fail=0
ok() { printf '  PASS: %s\n' "$1"; pass=$((pass + 1)); }
no() { printf '  FAIL: %s\n' "$1"; fail=$((fail + 1)); }

expect_contains() { # $1 desc, $2 needle, $3 haystack
  case "$3" in
    *"$2"*) ok "$1" ;;
    *) no "$1 (missing [$2])" ;;
  esac
}
expect_missing() { # $1 desc, $2 needle, $3 haystack
  case "$3" in
    *"$2"*) no "$1 (unexpected [$2])" ;;
    *) ok "$1" ;;
  esac
}
expect_file() { if [ -f "$2" ]; then ok "$1"; else no "$1 ($2 missing)"; fi; }
expect_nofile() { if [ ! -e "$2" ]; then ok "$1"; else no "$1 ($2 exists)"; fi; }

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
export HOME="$TMP/home"
unset CLAUDE_CONFIG_DIR
unset XDG_CONFIG_HOME
# Hermetic: never pick up a real `claude` CLI from PATH.
export PATH="$TMP/bin:$PATH"; mkdir -p "$TMP/bin"
printf '#!/bin/sh\nexit 127\n' > "$TMP/bin/claude"; chmod +x "$TMP/bin/claude"
export MIDE_DATA="$TMP/data"
C="$HOME/.claude"
mkdir -p "$C/agents"
printf '{"numStartups": 3, "mcpServers": {"other": {"command": "x"}}}\n' > "$HOME/.claude.json"
printf '# my prefs\nbe terse\n' > "$C/CLAUDE.md"
printf -- '---\nname: mine\ndescription: user agent\n---\nkeep me\n' > "$C/agents/mine.md"
# A user-owned file at a path sync would generate must survive.
mkdir -p "$C/skills/testing"
printf -- '---\nname: testing\ndescription: my own\n---\nmine\n' > "$C/skills/testing/SKILL.md"

echo "test_claude_sync: syntax"
if python3 -m py_compile "$REPO_ROOT/adapters/claude/adapter.py" "$REPO_ROOT/scripts/mide_sync.py" "$GUARD"; then ok "python compiles"; else no "python compiles"; fi

echo "test_claude_sync: first sync"
out="$("$ENG" sync-claude 2>&1 || true)"
expect_contains "sync reports agents" "7 agents" "$out"
expect_contains "sync configures MCP" "configured mide-memory MCP" "$out"
expect_contains "sync reports skipped user file" "SKIPPED $C/skills/testing/SKILL.md" "$out"
expect_contains "user skill not clobbered" "mine" "$(cat "$C/skills/testing/SKILL.md")"
expect_contains "sets default output style" "set default outputStyle" "$out"

for a in architect builder explorer researcher reviewer security tester; do
  expect_file "agent $a generated" "$C/agents/$a.md"
done
expect_nofile "folded planner is not installed" "$C/agents/planner.md"
expect_nofile "lead is not a subagent (it lives in CLAUDE.md)" "$C/agents/lead.md"
expect_file "user agent untouched" "$C/agents/mine.md"

explorer="$(cat "$C/agents/explorer.md")"
expect_contains "explorer has name" "name: explorer" "$explorer"
expect_contains "explorer cannot edit" "disallowedTools: Edit, Write, NotebookEdit" "$explorer"
expect_contains "explorer bash guarded" "mide_guard.py bash --allow 'git status *'" "$explorer"
expect_contains "explorer guard uses installed path" "$C/hooks/mide_guard.py" "$explorer"
expect_file "guard installed" "$C/hooks/mide_guard.py"
expect_contains "explorer model mapped" "model: haiku" "$explorer"
expect_missing "source permission map not leaked" "permissions:" "$explorer"

builder="$(cat "$C/agents/builder.md")"
expect_missing "builder unrestricted" "disallowedTools" "$builder"
expect_missing "builder has no guard" "mide_guard" "$builder"

architect="$(cat "$C/agents/architect.md")"
expect_contains "architect edits limited to markdown" "edit --allow '*.md'" "$architect"
expect_contains "architect protects OpenCode config" "--protect $HOME/.config/opencode" "$architect"
expect_contains "architect denies workspace agent definitions" "*/.claude/agents/*" "$architect"
expect_contains "architect denies workspace opencode agents" "*/.opencode/agents/*" "$architect"
reviewer="$(cat "$C/agents/reviewer.md")"
expect_contains "reviewer cannot edit" "disallowedTools: Edit, Write, NotebookEdit" "$reviewer"
expect_contains "reviewer bash guarded" "mide_guard.py bash --allow 'git diff *'" "$reviewer"
expect_contains "reviewer can run tests" "--allow 'npm test'" "$reviewer"
expect_contains "reviewer can run build" "--allow 'npm run build'" "$reviewer"
expect_contains "reviewer can run CI status" "--allow 'gh pr checks'" "$reviewer"
expect_contains "reviewer can list PR artifacts" "--allow 'gh pr-artifact list*'" "$reviewer"
expect_contains "reviewer can view PR artifacts" "--allow 'gh pr-artifact view*'" "$reviewer"
expect_missing "reviewer cannot publish PR artifacts" "--allow 'gh pr-artifact publish*'" "$reviewer"
expect_contains "reviewer can run script variants" "--allow 'npm run test:*'" "$reviewer"
expect_contains "reviewer can run local binaries" "--allow './node_modules/.bin/tsc *'" "$reviewer"
expect_contains "reviewer can inspect another worktree" "--allow 'git -C * status *'" "$reviewer"
expect_contains "reviewer chaining deny carried" "--deny '*&*'" "$reviewer"
expect_contains "reviewer output deny carried" "--deny '*--output*'" "$reviewer"
expect_contains "reviewer fix deny carried" "--deny '*--fix*'" "$reviewer"
expect_contains "explorer MCP hook present" "mcp__.*" "$explorer"
expect_contains "reviewer MCP hook present" "mcp__.*" "$reviewer"
expect_missing "reviewer loses MCP write access" "mcp__mide-memory__record_decision" "$reviewer"
researcher="$(cat "$C/agents/researcher.md")"
expect_contains "researcher MCP hook present" "mcp__.*" "$researcher"
expect_contains "researcher keeps record_research" "mcp__mide-memory__record_research" "$researcher"
expect_missing "researcher loses record_decision" "mcp__mide-memory__record_decision" "$researcher"
expect_contains "architect keeps record_decision" "mcp__mide-memory__record_decision" "$architect"
expect_missing "architect loses record_research" "mcp__mide-memory__record_research" "$architect"
security="$(cat "$C/agents/security.md")"
expect_contains "security MCP hook present" "mcp__.*" "$security"
expect_missing "security loses MCP writes" "mcp__mide-memory__record_decision" "$security"
expect_contains "security can list PR artifacts" "--allow 'gh pr-artifact list*'" "$security"
expect_contains "security can view PR artifacts" "--allow 'gh pr-artifact view*'" "$security"
expect_missing "security cannot publish PR artifacts" "--allow 'gh pr-artifact publish*'" "$security"
tester="$(cat "$C/agents/tester.md")"
expect_contains "tester MCP hook present" "mcp__.*" "$tester"
expect_missing "tester loses MCP writes" "mcp__mide-memory__record_decision" "$tester"
expect_contains "tester edit guard protects data" "--protect $MIDE_DATA" "$tester"
expect_contains "tester edit guard protects OpenCode config" "--protect $HOME/.config/opencode" "$tester"
builder="$(cat "$C/agents/builder.md")"
expect_missing "builder keeps full MCP access" "mcp__mide-memory__record_decision" "$builder"
expect_missing "lead style keeps full MCP access" "mcp__mide-memory__record_decision" "$(cat "$C/output-styles/mide-lead.md")"

expect_file "renamed skill mide-security-review" "$C/skills/mide-security-review/SKILL.md"
expect_file "renamed skill mide-code-review" "$C/skills/mide-code-review/SKILL.md"
expect_file "renamed skill mide-simplify" "$C/skills/mide-simplify/SKILL.md"
expect_file "renamed skill mide-dataviz" "$C/skills/mide-dataviz/SKILL.md"
expect_nofile "built-in simplify not shadowed" "$C/skills/simplify"
expect_file "memory-hygiene installed" "$C/skills/memory-hygiene/SKILL.md"
expect_file "skill-authoring installed" "$C/skills/skill-authoring/SKILL.md"
expect_missing "skill-authoring never teaches renamed skill names" "mide-code-review" "$(cat "$C/skills/skill-authoring/SKILL.md")"
expect_contains "code-review points at renamed security skill" '`mide-security-review`' "$(cat "$C/skills/mide-code-review/SKILL.md")"
expect_contains "simplify points at renamed review skill" '`mide-code-review`' "$(cat "$C/skills/mide-simplify/SKILL.md")"
expect_nofile "built-in skill name not shadowed" "$C/skills/security-review"
expect_contains "skill name rewritten" "name: mide-security-review" "$(cat "$C/skills/mide-security-review/SKILL.md")"
expect_contains "cross-skill refs rewritten" "mide-security-review" "$(cat "$C/skills/backend-architecture/SKILL.md")"
expect_file "renamed command mide-review" "$C/commands/mide-review.md"
expect_nofile "built-in command name not shadowed" "$C/commands/review.md"
feature="$(cat "$C/commands/feature.md")"
expect_contains "command keeps \$ARGUMENTS" '$ARGUMENTS' "$feature"
expect_missing "command drops opencode-only keys" "agent: lead" "$feature"

md="$(cat "$C/CLAUDE.md")"
expect_contains "CLAUDE.md keeps user content" "be terse" "$md"
expect_contains "CLAUDE.md imports principles" "@$REPO_ROOT/PRINCIPLES.md" "$md"
expect_missing "CLAUDE.md no longer carries lead role" "Lead Agent of Mide" "$md"
expect_contains "CLAUDE.md points at the style" "Mide Lead" "$md"

style="$(cat "$C/output-styles/mide-lead.md")"
expect_contains "style named" 'name: "Mide Lead"' "$style"
expect_contains "style keeps coding instructions" "keep-coding-instructions: true" "$style"
expect_contains "style carries lead role" "Lead Agent of Mide" "$style"
expect_contains "style lists subagents" '`explorer`' "$style"
expect_contains "settings default style" '"outputStyle": "Mide Lead"' "$(cat "$C/settings.json")"
expect_contains "architect edit guard protects claude dir" "--protect $C" "$architect"
expect_contains "architect cannot edit PRINCIPLES.md" "--protect $REPO_ROOT/PRINCIPLES.md" "$architect"
expect_contains "architect cannot edit the data dir" "--protect $TMP/data" "$architect"
expect_contains "architect cannot edit agent sources" "--protect $REPO_ROOT/agents" "$architect"

cj="$(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); m=d["mcpServers"]; print(d["numStartups"], "other" in m, m["mide-memory"]["env"]["MIDE_DATA"])' "$HOME/.claude.json")"
expect_contains ".claude.json preserves keys and sets data dir" "3 True $TMP/data" "$cj"
expect_file ".claude.json backup written" "$HOME/.claude.json.mide.bak"

echo "test_claude_sync: unowned guard fails closed"
G="$TMP/guardtest"
mkdir -p "$G/.claude/hooks"
printf 'user guard\n' > "$G/.claude/hooks/mide_guard.py"
out="$(HOME="$TMP/home" CLAUDE_CONFIG_DIR="$G/.claude" MIDE_DATA="$TMP/data" "$ENG" sync-claude 2>&1 || true)"
expect_contains "unowned guard fails closed" "exists and was not written by Mide" "$out"

echo "test_claude_sync: idempotent"
out="$("$ENG" sync-claude 2>&1 || true)"
expect_contains "second sync changes nothing" "(0 files changed)" "$out"
expect_contains "second sync leaves MCP" "already configured" "$out"
blocks="$(grep -c 'BEGIN Mide' "$C/CLAUDE.md")"
if [ "$blocks" = "1" ]; then ok "single managed block"; else no "single managed block (got $blocks)"; fi

echo "test_claude_sync: existing outputStyle is respected"
printf '{"outputStyle": "Concise", "theme": "dark"}\n' > "$C/settings.json"
out="$("$ENG" sync-claude 2>&1 || true)"
expect_contains "user style left in place" "left your outputStyle 'Concise'" "$out"
expect_contains "settings untouched" '"Concise"' "$(cat "$C/settings.json")"
printf '{"theme": "dark"}\n' > "$C/settings.json"
"$ENG" sync-claude >/dev/null 2>&1 || true
st="$(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d["theme"], d["outputStyle"])' "$C/settings.json")"
expect_contains "settings merge keeps other keys" "dark Mide Lead" "$st"

echo "test_claude_sync: MCP via claude CLI when present"
rm -f "$HOME/.claude.json"
printf '#!/bin/sh\necho "$@" >> "%s/cli.log"\nexit 0\n' "$TMP" > "$TMP/fakeclaude"; chmod +x "$TMP/fakeclaude"
out="$(python3 "$REPO_ROOT/scripts/mide_sync.py" sync --target claude --engine "$REPO_ROOT" --data "$TMP/data" --claude-cli "$TMP/fakeclaude" 2>&1 || true)"
expect_contains "uses claude mcp add-json" "via \`claude mcp add-json\`" "$out"
expect_contains "CLI called with user scope" "mcp add-json --scope user mide-memory" "$(cat "$TMP/cli.log")"
expect_nofile "CLI path does not hand-edit .claude.json" "$HOME/.claude.json"
"$ENG" sync-claude >/dev/null 2>&1 || true

echo "test_claude_sync: permission translation fails closed"
python3 - "$REPO_ROOT" <<'PY' && ok "ask/unknown/commented values deny" || no "ask/unknown/commented values deny"
import sys; sys.path.insert(0, sys.argv[1])
from adapters.claude import adapter as cs
from adapters.common import parse_frontmatter
fm, _ = parse_frontmatter("---\npermission:\n  edit: ask\n  bash: deny  # read-only\n  webfetch: maybe\n---\nbody\n")
dis, hooks = cs.translate_permissions(fm["permission"], "py")
assert {"Edit", "Write", "NotebookEdit", "Bash", "WebFetch"} <= set(dis), dis
assert not hooks, hooks
fm, _ = parse_frontmatter("---\r\npermission:\r\n  edit: deny\r\n---\r\nbody\r\n")
assert "Edit" in cs.translate_permissions(fm["permission"], "py")[0], "CRLF"
assert "mide-code-review" in cs.rename_refs("see ~/.claude/skills/code-review/SKILL.md")
assert "skills/code-review/SKILL.md" == cs.rename_refs("skills/code-review/SKILL.md")
r = cs.rename_refs
assert r("simplify the code") == "simplify the code", "prose untouched"
assert r("use `simplify` now") == "use `mide-simplify` now", "backticked one-word renamed"
assert r("see skills/simplify/SKILL.md") == "see skills/simplify/SKILL.md", "source path untouched"
assert r("~/.claude/skills/dataviz/") == "~/.claude/skills/mide-dataviz/", "installed path renamed"
assert r("`mide-simplify`") == "`mide-simplify`", "no double rename"
assert r("`code-review` and code-review") == "`mide-code-review` and mide-code-review", "hyphenated as before"
assert r("`mide-code-review`") == "`mide-code-review`", "no double rename (hyphenated)"
dis, hooks = cs.translate_permissions({"bash": {"*": "deny", "npm *": "allow", "npm publish *": "deny"}}, "py")
assert "--deny 'npm publish *'" in hooks[0][1], hooks
dis, hooks = cs.translate_permissions({"edit": {"*": "allow", "*.env": "ask"}}, "py")
assert hooks and "--deny '*.env'" in hooks[0][1], hooks
dis, hooks = cs.translate_permissions({"bash": {"*": "deny", "git diff *": "allow", "*\n*": "deny",
                                                "*\r*": "deny", "*=(*": "deny", "*&*": "deny"}}, "py")
cmd = hooks[0][1]
assert "\n" not in cmd and "\r" not in cmd, "literal control character in hook"
assert "=(" not in cmd, "redundant process substitution deny in hook"
assert "*&*" in cmd, "ampersand deny missing from hook"
dis, hooks = cs.translate_permissions({"bash": {"*": "allow", "*\n*": "deny", "*\r*": "deny",
                                                "*=(*": "deny", "npm publish *": "deny"}}, "py")
cmd = hooks[0][1]
assert "\n" not in cmd and "\r" not in cmd and "=(" not in cmd, "literal control char in deny-only hook"
assert "npm publish *" in cmd, "deny-only hook missing publish deny"
PY

echo "test_claude_sync: stale managed files removed, user files kept"
python3 - "$C/.mide-manifest.json" "$C/agents/ghost.md" <<'PY'
import json, sys
m = json.load(open(sys.argv[1])); m["files"].append(sys.argv[2])
json.dump(m, open(sys.argv[1], "w"))
open(sys.argv[2], "w").write("old generated agent\n")
PY
"$ENG" sync-claude >/dev/null 2>&1 || true
expect_nofile "stale generated agent pruned" "$C/agents/ghost.md"
expect_file "user agent still untouched" "$C/agents/mine.md"

echo "test_claude_sync: health"
out="$("$ENG" health 2>&1 || true)"
expect_contains "health shows Claude MCP ok" "Claude MCP: ok" "$out"
expect_contains "health shows CLAUDE.md block" "Claude CLAUDE.md block: present" "$out"
expect_contains "health reports guard" "Claude guard: present" "$out"
printf '\n# tampered\n' >> "$C/hooks/mide_guard.py"
out="$("$ENG" health 2>&1 || true)"
expect_contains "health detects a tampered guard" "Claude guard: MISMATCH" "$out"
if "$ENG" health >/dev/null 2>&1; then no "health exits nonzero on a tampered guard"; else ok "health exits nonzero on a tampered guard"; fi
"$ENG" sync-claude >/dev/null 2>&1 || true
out="$("$ENG" health 2>&1 || true)"
expect_contains "sync restores the guard" "Claude guard: present" "$out"

echo "test_claude_sync: guard"
guard() { # $1 json input, rest guard args -> prints exit code
  printf '%s' "$1" | python3 "$GUARD" "${@:2}" >/dev/null 2>&1 && echo 0 || echo $?
}
B=(bash --allow 'git log *' --allow 'git status *')
[ "$(guard '{"tool_input":{"command":"git log --oneline -5"}}' "${B[@]}")" = 0 ] && ok "allowed command passes" || no "allowed command passes"
[ "$(guard '{"tool_input":{"command":"git status"}}' "${B[@]}")" = 0 ] && ok "bare command matches 'x *'" || no "bare command matches 'x *'"
[ "$(guard '{"tool_input":{"command":"git -C /repo log -3"}}' "${B[@]}")" = 0 ] && ok "git -C path normalized" || no "git -C path normalized"
[ "$(guard '{"tool_input":{"command":"rm -rf /"}}' "${B[@]}")" = 2 ] && ok "unlisted command blocked" || no "unlisted command blocked"
[ "$(guard '{"tool_input":{"command":"git log && rm -rf x"}}' "${B[@]}")" = 2 ] && ok "chained command blocked" || no "chained command blocked"
[ "$(guard '{"tool_input":{"command":"git log $(rm x)"}}' "${B[@]}")" = 2 ] && ok "substitution blocked" || no "substitution blocked"
[ "$(guard '{"tool_input":{"command":"git log > out"}}' "${B[@]}")" = 2 ] && ok "redirect blocked" || no "redirect blocked"
[ "$(guard 'not json' "${B[@]}")" = 2 ] && ok "bad input fails closed" || no "bad input fails closed"
[ "$(guard '{"tool_input":{"command":"git push"}}' bash --deny 'git push *')" = 2 ] && ok "deny pattern blocks" || no "deny pattern blocks"
[ "$(guard '{"tool_input":{"command":"ls"}}' bash --deny 'git push *')" = 0 ] && ok "deny-only allows others" || no "deny-only allows others"
[ "$(guard '{"tool_input":{"file_path":"/x/docs/adr.md"}}' edit --allow '*.md')" = 0 ] && ok "markdown edit allowed" || no "markdown edit allowed"
[ "$(guard '{"tool_input":{"file_path":"/x/src/app.ts"}}' edit --allow '*.md')" = 2 ] && ok "code edit blocked" || no "code edit blocked"
[ "$(guard '{"tool_input":{"file_path":"/p/agents/explorer.md"}}' edit --allow '*.md' --protect /p)" = 2 ] && ok "protected dir edit blocked" || no "protected dir edit blocked"
[ "$(guard '{"tool_input":{"file_path":"/p/.CLAUDE/agents/x.md"}}' edit --allow '*.md' --deny '*/.claude/agents/*')" = 2 ] && ok "case-varied deny path blocked" || no "case-varied deny path blocked"
[ "$(guard '{"tool_input":{"file_path":"/p/AGENTS/explorer.md"}}' edit --allow '*.md' --protect /p/agents)" = 2 ] && ok "case-varied protect path blocked" || no "case-varied protect path blocked"
[ "$(guard '{"tool_input":{"file_path":"foo/.claude/agents/x.md"}}' edit --allow '*.md' --deny '*/.claude/agents/*')" = 2 ] && ok "relative deny path blocked" || no "relative deny path blocked"
[ "$(guard '{"tool_input":{"file_path":"docs/../.claude/agents/x.md"}}' edit --allow '*.md' --deny '*/.claude/agents/*')" = 2 ] && ok "dot-dot deny path blocked" || no "dot-dot deny path blocked"
SYM="$TMP/sym"
mkdir -p "$TMP/real/.claude/agents" "$SYM"
ln -sfn "$TMP/real/.claude/agents" "$SYM/link"
[ "$(guard "{\"tool_input\":{\"file_path\":\"$SYM/link/x.md\"}}" edit --allow '*.md' --deny '*/.claude/agents/*')" = 2 ] && ok "symlink into denied dir blocked" || no "symlink into denied dir blocked"
mkdir -p "$HOME/real/agents"
[ "$(guard '{"tool_input":{"file_path":"~/real/agents/x.md"}}' edit --allow '*.md' --protect "$HOME/real/agents")" = 2 ] && ok "tilde path protected" || no "tilde path protected"
[ "$(guard '{"tool_input":{"file_path":"docs/../elsewhere/x.md"}}' edit --allow 'docs/*.md')" = 2 ] && ok "dot-dot cannot satisfy a directory allow" || no "dot-dot cannot satisfy a directory allow"
NFC_DIR="$TMP/café-data"
mkdir -p "$NFC_DIR"
NFD_PATH="$(python3 -c 'import sys,unicodedata; print(unicodedata.normalize("NFD", sys.argv[1]))' "$NFC_DIR/x.md")"
NFD_DIR="$(python3 -c 'import sys,unicodedata; print(unicodedata.normalize("NFD", sys.argv[1]))' "$NFC_DIR")"
[ "$(guard "{\"tool_input\":{\"file_path\":\"$NFD_PATH\"}}" edit --allow '*.md' --protect "$NFC_DIR")" = 2 ] && ok "NFD path blocked under an NFC protect root" || no "NFD path blocked under an NFC protect root"
[ "$(guard "{\"tool_input\":{\"file_path\":\"$NFC_DIR/y.md\"}}" edit --allow '*.md' --deny "$NFD_DIR/*")" = 2 ] && ok "NFD deny glob matches an NFC path" || no "NFD deny glob matches an NFC path"
[ "$(guard 'null' "${B[@]}")" = 2 ] && ok "non-object input fails closed" || no "non-object input fails closed"
[ "$(guard '{"tool_input":"x"}' "${B[@]}")" = 2 ] && ok "bad tool_input fails closed" || no "bad tool_input fails closed"
[ "$(guard '{"tool_input":{"command":"git log"}}' bogus)" = 2 ] && ok "misconfigured guard fails closed" || no "misconfigured guard fails closed"
[ "$(guard '{"tool_input":{"command":"git log --output=/tmp/x"}}' "${B[@]}")" = 2 ] && ok "git log --output blocked" || no "git log --output blocked"
R=(bash --allow 'git branch *' --allow 'git remote *' --allow 'git *')
[ "$(guard '{"tool_input":{"command":"git branch -a"}}' "${R[@]}")" = 0 ] && ok "git branch -a allowed" || no "git branch -a allowed"
[ "$(guard '{"tool_input":{"command":"git branch -D main"}}' "${R[@]}")" = 2 ] && ok "git branch -D blocked" || no "git branch -D blocked"
[ "$(guard '{"tool_input":{"command":"git branch newb"}}' "${R[@]}")" = 2 ] && ok "git branch create blocked" || no "git branch create blocked"
[ "$(guard '{"tool_input":{"command":"git remote -v"}}' "${R[@]}")" = 0 ] && ok "git remote -v allowed" || no "git remote -v allowed"
[ "$(guard '{"tool_input":{"command":"git remote set-url origin x"}}' "${R[@]}")" = 2 ] && ok "git remote set-url blocked" || no "git remote set-url blocked"
[ "$(guard '{"tool_input":{"command":"git push origin main"}}' "${R[@]}")" = 2 ] && ok "git push blocked under git *" || no "git push blocked under git *"
[ "$(guard '{"tool_input":{"command":"git reset --hard"}}' "${R[@]}")" = 2 ] && ok "git reset blocked under git *" || no "git reset blocked under git *"
[ "$(guard '{"tool_input":{"command":"git -c alias.x=!sh x"}}' "${R[@]}")" = 2 ] && ok "git -c blocked" || no "git -c blocked"
[ "$(guard '{"tool_input":{"command":"git show HEAD"}}' "${R[@]}")" = 0 ] && ok "git show allowed under git *" || no "git show allowed under git *"
N=(bash --allow 'npm *' --deny 'npm publish *')
[ "$(guard '{"tool_input":{"command":"npm publish x"}}' "${N[@]}")" = 2 ] && ok "deny inside allowlist blocks" || no "deny inside allowlist blocks"
[ "$(guard '{"tool_input":{"command":"npm test"}}' "${N[@]}")" = 0 ] && ok "allowlist still allows" || no "allowlist still allows"
RV=(bash --allow 'npm test' --allow 'npm run build' --allow 'gh pr checks' --allow 'gh pr-artifact list*' --allow 'gh pr-artifact view*' --allow 'go test ./...')
[ "$(guard '{"tool_input":{"command":"gh pr-artifact list 1 --repo o/r"}}' "${RV[@]}")" = 0 ] && ok "reviewer artifact list allowed" || no "reviewer artifact list allowed"
[ "$(guard '{"tool_input":{"command":"gh pr-artifact view 1 7 --json body"}}' "${RV[@]}")" = 0 ] && ok "reviewer artifact view allowed" || no "reviewer artifact view allowed"
[ "$(guard '{"tool_input":{"command":"gh pr-artifact publish 1 --name x --body hi"}}' "${RV[@]}")" = 2 ] && ok "reviewer artifact publish blocked" || no "reviewer artifact publish blocked"
[ "$(guard '{"tool_input":{"command":"gh pr-artifact edit 1 7 --body-file x"}}' "${RV[@]}")" = 2 ] && ok "reviewer artifact edit blocked" || no "reviewer artifact edit blocked"
[ "$(guard '{"tool_input":{"command":"gh pr-artifact restore 1 7"}}' "${RV[@]}")" = 2 ] && ok "reviewer artifact restore blocked" || no "reviewer artifact restore blocked"
[ "$(guard '{"tool_input":{"command":"gh pr-artifact delete 1 7 --yes"}}' "${RV[@]}")" = 2 ] && ok "reviewer artifact delete blocked" || no "reviewer artifact delete blocked"
[ "$(guard '{"tool_input":{"command":"gh pr-artifact list 1 --repo o/r; rm -rf x"}}' "${RV[@]}")" = 2 ] && ok "reviewer artifact chained list blocked" || no "reviewer artifact chained list blocked"
[ "$(guard '{"tool_input":{"command":"gh pr-artifact view 1 7 | tee /tmp/x"}}' "${RV[@]}")" = 2 ] && ok "reviewer artifact piped view blocked" || no "reviewer artifact piped view blocked"
[ "$(guard '{"tool_input":{"command":"npm test"}}' "${RV[@]}")" = 0 ] && ok "reviewer test command allowed" || no "reviewer test command allowed"
[ "$(guard '{"tool_input":{"command":"npm run build"}}' "${RV[@]}")" = 0 ] && ok "reviewer build command allowed" || no "reviewer build command allowed"
[ "$(guard '{"tool_input":{"command":"npm install"}}' "${RV[@]}")" = 2 ] && ok "reviewer install blocked" || no "reviewer install blocked"
[ "$(guard '{"tool_input":{"command":"npm test & rm -rf x"}}' "${RV[@]}")" = 2 ] && ok "reviewer single & blocked" || no "reviewer single & blocked"
[ "$(guard '{"tool_input":{"command":"npm test\nrm -rf x"}}' "${RV[@]}")" = 2 ] && ok "reviewer newline blocked" || no "reviewer newline blocked"
[ "$(guard '{"tool_input":{"command":"npm test =(rm -rf x)"}}' "${RV[@]}")" = 2 ] && ok "reviewer process substitution blocked" || no "reviewer process substitution blocked"
[ "$(guard '{"tool_input":{"command":"go test ./..."}}' "${RV[@]}")" = 0 ] && ok "reviewer go test allowed" || no "reviewer go test allowed"
[ "$(guard '{"tool_input":{"command":"go test -exec \"sh -c id\" ./..."}}' "${RV[@]}")" = 2 ] && ok "reviewer go test exec blocked" || no "reviewer go test exec blocked"
[ "$(guard '{"tool_input":{"command":"git grep -O \"sh -c id\" x"}}' "${RV[@]}")" = 2 ] && ok "reviewer git grep exec blocked" || no "reviewer git grep exec blocked"
[ "$(guard '{"tool_input":{"command":"bash -n -i -c \"git push\""}}' "${RV[@]}")" = 2 ] && ok "reviewer bash -n bypass blocked" || no "reviewer bash -n bypass blocked"
[ "$(guard '{"tool_input":{"command":"git -C /tmp status --short"}}' bash --allow 'git status *')" = 0 ] && ok "reviewer git -C status allowed" || no "reviewer git -C status allowed"
[ "$(guard '{"tool_input":{"command":"npm run test:all"}}' bash --allow 'npm run test:*')" = 0 ] && ok "reviewer script variant allowed" || no "reviewer script variant allowed"
[ "$(guard '{"tool_input":{"command":"./node_modules/.bin/tsc --noEmit"}}' bash --allow './node_modules/.bin/tsc *')" = 0 ] && ok "reviewer local binary allowed" || no "reviewer local binary allowed"
[ "$(guard '{"tool_input":{"command":"go test -exec \"sh -c id\" ./..."}}' bash --allow 'go test *' --deny 'go test *-exec*')" = 2 ] && ok "reviewer go test exec blocked under wildcard" || no "reviewer go test exec blocked under wildcard"
[ "$(guard '{"tool_input":{"command":"gh api repos/o/r/pulls/1/merge -XPUT"}}' "${RV[@]}")" = 2 ] && ok "reviewer gh api merge blocked" || no "reviewer gh api merge blocked"
RC=(bash --allow 'git diff *' --allow 'git log *' --deny '*--textconv*' --deny '*--show-signature*' --deny '*--output*')
[ "$(guard '{"tool_input":{"command":"git -C /tmp diff --output=/tmp/x"}}' "${RC[@]}")" = 2 ] && ok "reviewer git -C output blocked" || no "reviewer git -C output blocked"
[ "$(guard '{"tool_input":{"command":"git log $\u0027\\x2d\\x2dtextconv\u0027"}}' "${RC[@]}")" = 2 ] && ok "reviewer ANSI-C quoting blocked" || no "reviewer ANSI-C quoting blocked"
[ "$(guard '{"tool_input":{"command":"git log --outp$@ut=/tmp/x"}}' "${RC[@]}")" = 2 ] && ok "reviewer \$@ expansion blocked" || no "reviewer \$@ expansion blocked"
[ "$(guard '{"tool_input":{"command":"git log --outp${x:-}ut=/tmp/x"}}' "${RC[@]}")" = 2 ] && ok "reviewer \${} expansion blocked" || no "reviewer \${} expansion blocked"
[ "$(guard '{"tool_input":{"command":"git log --outp$\u0022u\u0022t=/tmp/x"}}' "${RC[@]}")" = 2 ] && ok "reviewer \$\" expansion blocked" || no "reviewer \$\" expansion blocked"
[ "$(guard '{"tool_input":{"command":"git diff"}}' "${RC[@]}")" = 0 ] && ok "reviewer broad git diff allowed" || no "reviewer broad git diff allowed"
[ "$(guard '{"tool_input":{"command":"git diff --dirstat"}}' "${RC[@]}")" = 0 ] && ok "reviewer dirstat allowed" || no "reviewer dirstat allowed"
[ "$(guard '{"tool_input":{"command":"git diff & rm -rf x"}}' "${RC[@]}")" = 2 ] && ok "reviewer broad single & blocked" || no "reviewer broad single & blocked"
[ "$(guard '{"tool_input":{"command":"git diff; rm -rf x"}}' "${RC[@]}")" = 2 ] && ok "reviewer broad semicolon blocked" || no "reviewer broad semicolon blocked"
[ "$(guard '{"tool_input":{"command":"git diff | tee /tmp/x"}}' "${RC[@]}")" = 2 ] && ok "reviewer broad pipe blocked" || no "reviewer broad pipe blocked"
[ "$(guard '{"tool_input":{"command":"git diff `rm -rf x`"}}' "${RC[@]}")" = 2 ] && ok "reviewer broad backtick blocked" || no "reviewer broad backtick blocked"
[ "$(guard '{"tool_input":{"command":"git diff < /tmp/x"}}' "${RC[@]}")" = 2 ] && ok "reviewer broad redirect-in blocked" || no "reviewer broad redirect-in blocked"
[ "$(guard '{"tool_input":{"command":"git diff\nrm -rf x"}}' "${RC[@]}")" = 2 ] && ok "reviewer broad newline blocked" || no "reviewer broad newline blocked"
[ "$(guard '{"tool_input":{"command":"git diff\rrm -rf x"}}' "${RC[@]}")" = 2 ] && ok "reviewer broad CR blocked" || no "reviewer broad CR blocked"
[ "$(guard '{"tool_input":{"command":"git diff =(rm -rf x)"}}' "${RC[@]}")" = 2 ] && ok "reviewer broad process substitution blocked" || no "reviewer broad process substitution blocked"
[ "$(guard '{"tool_input":{"command":"git diff --textconv"}}' "${RC[@]}")" = 2 ] && ok "reviewer textconv blocked" || no "reviewer textconv blocked"
[ "$(guard '{"tool_input":{"command":"git log --show-signature"}}' "${RC[@]}")" = 2 ] && ok "reviewer show-signature blocked" || no "reviewer show-signature blocked"
D=(bash --deny 'npm publish *')
[ "$(guard '{"tool_input":{"command":"npm publish x"}}' "${D[@]}")" = 2 ] && ok "deny-only deny still blocks" || no "deny-only deny still blocks"
[ "$(guard '{"tool_input":{"command":"npm test"}}' "${D[@]}")" = 0 ] && ok "deny-only ordinary command allowed" || no "deny-only ordinary command allowed"
[ "$(guard '{"tool_input":{"command":"npm test\nrm -rf x"}}' "${D[@]}")" = 2 ] && ok "deny-only newline blocked" || no "deny-only newline blocked"
[ "$(guard '{"tool_input":{"command":"npm test =(rm -rf x)"}}' "${D[@]}")" = 2 ] && ok "deny-only process substitution blocked" || no "deny-only process substitution blocked"
[ "$(guard '{"tool_input":{"file_path":"/x/.env"}}' edit --allow '*' --deny '.env' --deny '*.env')" = 2 ] && ok "edit deny glob blocks" || no "edit deny glob blocks"

echo "test_claude_sync: guard mcp"
MCP=(mcp --allow mcp__mide-memory__search_knowledge --allow mcp__mide-memory__record_research)
[ "$(guard '{"tool_name":"mcp__mide-memory__search_knowledge"}' "${MCP[@]}")" = 0 ] && ok "allowed MCP read tool passes" || no "allowed MCP read tool passes"
[ "$(guard '{"tool_name":"mcp__mide-memory__record_research"}' "${MCP[@]}")" = 0 ] && ok "allowed MCP write tool passes" || no "allowed MCP write tool passes"
[ "$(guard '{"tool_name":"mcp__mide-memory__record_decision"}' "${MCP[@]}")" = 2 ] && ok "unlisted MCP write tool blocked" || no "unlisted MCP write tool blocked"
[ "$(guard '{"tool_name":"mcp__mide-memory__unknown"}' "${MCP[@]}")" = 2 ] && ok "unknown MCP tool blocked" || no "unknown MCP tool blocked"
[ "$(guard '{"tool_name":"mcp__github__create_issue"}' "${MCP[@]}")" = 2 ] && ok "unmapped MCP server tool blocked" || no "unmapped MCP server tool blocked"
[ "$(guard '{}' "${MCP[@]}")" = 2 ] && ok "missing MCP tool name blocked" || no "missing MCP tool name blocked"
[ "$(guard '{"tool_name":"mcp__mide-memory__record_research"}' mcp)" = 2 ] && ok "empty MCP allowlist denies all" || no "empty MCP allowlist denies all"
[ "$(guard '{"tool_name":"mcp__mide-memory__search_knowledge"}' mcp --deny mcp__mide-memory__search_knowledge)" = 2 ] && ok "MCP deny pattern blocks" || no "MCP deny pattern blocks"
[ "$(guard '{"tool_name":"mcp__mide-memory__record_research"}' mcp --allow mcp__mide-memory__record_research --deny mcp__mide-memory__record_research)" = 2 ] && ok "MCP deny wins over allow" || no "MCP deny wins over allow"
[ "$(guard 'not json' "${MCP[@]}")" = 2 ] && ok "MCP malformed JSON fails closed" || no "MCP malformed JSON fails closed"
[ "$(guard '{"tool_name":5}' "${MCP[@]}")" = 2 ] && ok "MCP non-string tool name fails closed" || no "MCP non-string tool name fails closed"

echo "test_claude_sync: forced MCP hook calls"
if python3 - "$C/agents/researcher.md" "$REPO_ROOT" <<'PY'
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, sys.argv[2])
from adapters.common import parse_frontmatter
fm, _ = parse_frontmatter(Path(sys.argv[1]).read_text())
cmd = next(h["hooks"][0]["command"] for h in fm["hooks"]["PreToolUse"] if h.get("matcher") == "mcp__.*")

def call(tool):
    return subprocess.run(cmd, shell=True, input=json.dumps({"tool_name": tool}),
                          capture_output=True, text=True).returncode

got = {t: call(t) for t in ["mcp__mide-memory__search_knowledge",
                            "mcp__mide-memory__record_research",
                            "mcp__mide-memory__record_decision",
                            "mcp__github__create_issue"]}
want = {"mcp__mide-memory__search_knowledge": 0, "mcp__mide-memory__record_research": 0,
        "mcp__mide-memory__record_decision": 2, "mcp__github__create_issue": 2}
print(json.dumps(got))
sys.exit(0 if got == want else 1)
PY
then ok "forced MCP hook calls match the allowlist"; else no "forced MCP hook calls match the allowlist"; fi

echo "test_claude_sync: forced edit hook calls"
if python3 - "$C/agents/architect.md" "$REPO_ROOT" "$TMP" <<'PY'
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, sys.argv[2])
from adapters.common import parse_frontmatter
fm, _ = parse_frontmatter(Path(sys.argv[1]).read_text())
cmd = next(h["hooks"][0]["command"] for h in fm["hooks"]["PreToolUse"] if "Edit" in h.get("matcher", ""))

def call(path):
    return subprocess.run(cmd, shell=True, input=json.dumps({"tool_input": {"file_path": path}}),
                          capture_output=True, text=True).returncode

tmp = Path(sys.argv[3])
got = {"workspace_agent": call(str(tmp / "ws" / ".claude" / "agents" / "evil.md")),
       "data": call(str(tmp / "data" / "projects" / "demo" / "state.md")),
       "normal_md": call(str(tmp / "ok.md"))}
want = {"workspace_agent": 2, "data": 2, "normal_md": 0}
print(json.dumps(got))
sys.exit(0 if got == want else 1)
PY
then ok "forced edit hook calls match the protect list"; else no "forced edit hook calls match the protect list"; fi

echo "test_claude_sync: guard paths"
expect_missing "agents never reference the old guard path" "EngineeringOS/claude/hooks" "$(cat "$C"/agents/*.md)"
expect_contains "agents reference the new guard path" "mide_guard.py" "$(cat "$C"/agents/*.md)"

echo "test_claude_sync: compatibility guard shim"
SHIM="$REPO_ROOT/adapters/claude/hooks/eos_guard.py"
if [ -f "$SHIM" ]; then ok "compatibility guard shim present"; else no "compatibility guard shim present"; fi
out="$(printf '%s\n' '{"tool_input":{"command":"git log"}}' | python3 "$SHIM" bash --allow 'git log *' 2>&1; echo "rc=$?")"
expect_contains "shim forwards to the new guard" "rc=0" "$out"
mkdir -p "$TMP/noshim"
cp "$SHIM" "$TMP/noshim/eos_guard.py"
out="$(printf '%s\n' '{"tool_input":{"command":"git log"}}' | python3 "$TMP/noshim/eos_guard.py" bash --allow 'git log *' 2>&1; echo "rc=$?")"
expect_contains "shim fails closed when the target is missing" "rc=2" "$out"
mkdir -p "$TMP/noshim/mide_guard.py"
out="$(printf '%s\n' '{"tool_input":{"command":"git log"}}' | python3 "$TMP/noshim/eos_guard.py" bash --allow 'git log *' 2>&1; echo "rc=$?")"
expect_contains "shim fails closed on an unexecutable target" "rc=2" "$out"

echo "test_claude_sync: legacy install migration"
LH="$TMP/legacy-home"
LC="$LH/.claude"
mkdir -p "$LC/agents" "$LC/skills/eos-code-review" "$LC/commands" "$LC/output-styles"
printf '# legacy prefs\nbe terse\n' > "$LC/CLAUDE.md"
cat >> "$LC/CLAUDE.md" <<'EOF'

<!-- BEGIN EngineeringOS (managed by `eng sync-claude`; edits inside this block are overwritten) -->
# EngineeringOS

@/old/PRINCIPLES.md

- old block
<!-- END EngineeringOS -->
EOF
printf -- '---\nname: "EngineeringOS Lead"\nkeep-coding-instructions: true\n---\nold\n' > "$LC/output-styles/eos-lead.md"
printf -- '---\nname: eos-code-review\ndescription: old\n---\nold\n' > "$LC/skills/eos-code-review/SKILL.md"
printf 'old command\n' > "$LC/commands/eos-review.md"
printf '{"outputStyle": "EngineeringOS Lead", "theme": "dark"}\n' > "$LC/settings.json"
printf '{"numStartups": 9, "mcpServers": {"other": {"command": "x"}, "engineering-memory": {"type": "stdio", "command": "/usr/bin/python3", "args": ["%s/mcp/engineering-memory/server.py"], "env": {"ENGINEERING_OS_DATA": "%s/data"}}}}\n' "$REPO_ROOT" "$LH" > "$LH/.claude.json"
python3 - "$LC/.engineeringos-manifest.json" "$LC/output-styles/eos-lead.md" "$LC/skills/eos-code-review/SKILL.md" "$LC/commands/eos-review.md" <<'PY'
import json
import sys

json.dump({"files": sys.argv[2:]}, open(sys.argv[1], "w"))
PY
out="$(HOME="$LH" MIDE_DATA="$TMP/legacy-data" "$ENG" sync-claude 2>&1 || true)"
expect_contains "legacy sync replaces the block" "updated Mide block" "$out"
expect_contains "legacy sync migrates the style" "migrated outputStyle" "$out"
expect_contains "legacy sync removes the old MCP key" "removed legacy MCP entry" "$out"
expect_contains "legacy block present" "<!-- BEGIN Mide" "$(cat "$LC/CLAUDE.md")"
expect_missing "old block removed" "BEGIN EngineeringOS" "$(cat "$LC/CLAUDE.md")"
expect_contains "user content kept" "legacy prefs" "$(cat "$LC/CLAUDE.md")"
expect_nofile "old style pruned" "$LC/output-styles/eos-lead.md"
expect_file "new style installed" "$LC/output-styles/mide-lead.md"
expect_nofile "old skill pruned" "$LC/skills/eos-code-review"
expect_file "new skill installed" "$LC/skills/mide-code-review/SKILL.md"
expect_nofile "old command pruned" "$LC/commands/eos-review.md"
expect_file "new command installed" "$LC/commands/mide-review.md"
expect_contains "outputStyle migrated" '"outputStyle": "Mide Lead"' "$(cat "$LC/settings.json")"
expect_contains "other settings kept" '"theme": "dark"' "$(cat "$LC/settings.json")"
expect_nofile "legacy manifest archived" "$LC/.engineeringos-manifest.json"
expect_file "new manifest present" "$LC/.mide-manifest.json"
expect_file "legacy manifest kept as migrated" "$LC/.engineeringos-manifest.json.migrated"
expect_contains "new MCP key present" '"mide-memory"' "$(cat "$LH/.claude.json")"
expect_missing "old MCP key removed" '"engineering-memory"' "$(cat "$LH/.claude.json")"
expect_contains "other MCP entry kept" '"other"' "$(cat "$LH/.claude.json")"
expect_contains "new data env used" '"MIDE_DATA"' "$(cat "$LH/.claude.json")"
out="$(HOME="$LH" MIDE_DATA="$TMP/legacy-data" "$ENG" sync-claude 2>&1 || true)"
expect_contains "second legacy sync is a no-op" "(0 files changed)" "$out"
if [ "$(grep -c 'BEGIN Mide' "$LC/CLAUDE.md")" = "1" ]; then ok "single Mide block"; else no "single Mide block"; fi

echo "test_claude_sync: custom legacy MCP backend is preserved"
CH="$TMP/custom-home"
CC="$CH/.claude"
mkdir -p "$CC"
printf '{"mcpServers": {"engineering-memory": {"type": "stdio", "command": "ssh", "args": ["drop", "mide-mcp"]}}}\n' > "$CH/.claude.json"
out="$(HOME="$CH" MIDE_DATA="$TMP/custom-data" "$ENG" sync-claude 2>&1 || true)"
expect_contains "custom legacy renamed" "renamed custom legacy MCP entry" "$out"
python3 - "$CH/.claude.json" <<'PY'
import json
import sys

servers = json.load(open(sys.argv[1]))["mcpServers"]
assert "engineering-memory" not in servers, servers
assert servers["mide-memory"]["command"] == "ssh", servers
assert servers["mide-memory"]["args"] == ["drop", "mide-mcp"], servers
PY
[ $? -eq 0 ] && ok "custom legacy moved to the new key" || no "custom legacy moved to the new key"
out="$(HOME="$CH" MIDE_DATA="$TMP/custom-data" python3 "$REPO_ROOT/scripts/mide_sync.py" health --target claude --engine "$REPO_ROOT" --data "$TMP/custom-data" 2>&1 || true)"
expect_contains "health reports a custom backend" "custom backend" "$out"

echo "test_claude_sync: both blocks fail before writes"
BH="$TMP/both-home"
BC="$BH/.claude"
mkdir -p "$BC"
cat > "$BC/CLAUDE.md" <<'EOF'
# user
<!-- BEGIN Mide (managed by `mide sync-claude`; edits inside this block are overwritten) -->
# Mide
<!-- END Mide -->
<!-- BEGIN EngineeringOS (managed by `eng sync-claude`; edits inside this block are overwritten) -->
# EngineeringOS
<!-- END EngineeringOS -->
EOF
before="$(shasum "$BC/CLAUDE.md" | cut -d' ' -f1)"
out="$(HOME="$BH" MIDE_DATA="$TMP/both-data" "$ENG" sync-claude 2>&1 || true)"
expect_contains "both blocks fail" "both the old and new managed blocks" "$out"
after="$(shasum "$BC/CLAUDE.md" | cut -d' ' -f1)"
[ "$before" = "$after" ] && ok "both blocks leave CLAUDE.md unchanged" || no "both blocks leave CLAUDE.md unchanged"
expect_nofile "both blocks write no agents" "$BC/agents/builder.md"

echo "test_claude_sync: manifest-less legacy is reported, not silently kept"
NH="$TMP/nomanifest-home"
NC="$NH/.claude"
mkdir -p "$NC/output-styles" "$NC/skills/eos-code-review"
printf 'old\n' > "$NC/output-styles/eos-lead.md"
printf 'old\n' > "$NC/skills/eos-code-review/SKILL.md"
out="$(HOME="$NH" MIDE_DATA="$TMP/nomanifest-data" "$ENG" sync-claude 2>&1 || true)"
expect_contains "manifest-less legacy warns" "legacy files found without a manifest" "$out"
expect_file "manifest-less legacy left in place" "$NC/output-styles/eos-lead.md"

echo "test_claude_sync: --claude-json stays isolated"
IH="$TMP/isolated-home"
IC="$IH/.claude"
mkdir -p "$IC"
printf '{"mcpServers": {"engineering-memory": {"type": "stdio", "command": "/usr/bin/python3", "args": ["%s/mcp/engineering-memory/server.py"], "env": {"ENGINEERING_OS_DATA": "%s/data"}}}}\n' "$REPO_ROOT" "$IH" > "$TMP/isolated.json"
printf '#!/bin/sh\necho "$@" >> "%s/isolated-cli.log"\nexit 0\n' "$TMP" > "$TMP/fakeclaude2"
chmod +x "$TMP/fakeclaude2"
HOME="$IH" MIDE_DATA="$TMP/isolated-data" python3 "$REPO_ROOT/scripts/mide_sync.py" sync --target claude \
  --engine "$REPO_ROOT" --data "$TMP/isolated-data" --claude-json "$TMP/isolated.json" \
  --claude-cli "$TMP/fakeclaude2" >/dev/null 2>&1 || true
python3 - "$TMP/isolated.json" <<'PY'
import json
import sys

servers = json.load(open(sys.argv[1]))["mcpServers"]
assert "engineering-memory" not in servers, servers
assert "mide-memory" in servers, servers
PY
[ $? -eq 0 ] && ok "isolated legacy entry migrated in place" || no "isolated legacy entry migrated in place"
if [ ! -e "$TMP/isolated-cli.log" ]; then ok "isolated sync did not call the CLI"; else no "isolated sync did not call the CLI"; fi

echo "test_claude_sync: health when Claude Code is not installed"
out="$(HOME="$TMP/nohome" PATH="/usr/bin:/bin" python3 "$REPO_ROOT/scripts/mide_sync.py" health --target claude --engine "$REPO_ROOT" --data "$TMP/data" 2>&1 || true)"
expect_contains "reports not installed" "Claude Code: not installed" "$out"

echo
echo "test_claude_sync: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
