# ADR: MCP tool allowlist for read-only agents

- Status: Accepted
- Date: 2026-12-07
- Deciders: Operator (Ay7ot), Mide lead
- Builds on: `agents/researcher.md`, `adapters/common.py`, `adapters/opencode/adapter.py`, `adapters/claude/adapter.py`, `adapters/claude/hooks/mide_guard.py`

## Context

Read-only agents were read-only over code, but the `mide-memory` MCP server
exposed every write tool to every agent. The researcher could call
`update_project_state`, `record_decision`, `record_task` and `update_task`, not
just `record_research`. The prompt rule was the only restriction. After the
research handoff made the researcher a trusted evidence source, a prompt
injection or a model mistake could alter project state or decisions.

The neutral permission model had no way to express MCP tool access. OpenCode V1
and V2 both match permission keys against the underlying tool name, including
`<server>_<tool>`, and Claude Code can enforce a `PreToolUse` hook on
`mcp__<server>__*`. The missing piece was a neutral source shape and an adapter
translation.

## Decision

1. Add a neutral permission capability:
   `"mcp:<server>": {"*": "deny", "<tool>": "allow"}`. The `"*"` default must be
   `"deny"`; the loader rejects anything else. This is a fail-closed allowlist.
2. OpenCode V2 renders `<server>_*` deny plus `<server>_<tool>` allow rules, in
   that order. OpenCode V1 renders the same keys in the `permission` map. The
   real `opencode --standalone debug agents` output confirms the V2 rules.
3. Claude Code gets a `PreToolUse` hook on `mcp__<server>__*` with a new guard
   mode: `mide_guard.py mcp --allow <tool>... --deny <tool>...`. The guard
   denies any tool that is not in the allowlist, and any deny wins. An empty
   allowlist denies every tool from that server.
4. Read-only agents get the allowlist:
   - researcher: all MCP read tools plus `record_research`.
   - architect: all MCP read tools plus `record_decision`.
   - explorer, reviewer, security, tester: all MCP read tools only.
   - builder and lead keep full MCP access.
5. Claude Agent frontmatter gets the matching hook; OpenCode gets the matching
   permission rules. Both adapters fail closed if the source shape is wrong.
6. Tests cover the loader rejection, the V1 and V2 translation, the Claude hook
   and guard allowlist, and the generated agents in both editors.

## Alternatives

- **Prompt-only restriction.** Rejected: it is not enforcement. A prompt
  injection or a future prompt edit can remove it.
- **Deny the known write tools by name.** Rejected: a new write tool added to the
  MCP server would be allowed by default.
- **Remove MCP access from read-only agents.** Rejected: they need the read
  tools for project context, decisions, research and tasks.
- **Server-side per-agent restriction.** Deferred: the stdio MCP server does not
  receive an agent identity. Per-agent enforcement at the server would require
  an editor-specific environment or registration change, not just a source
  permission.

## Consequences

- Read-only agents lose MCP write tools at the permission layer. The researcher
  keeps only `record_research`; the architect keeps only `record_decision`.
- The lead and builder keep full MCP access because they own state and task
  updates.
- The neutral source gains one capability syntax. Both supported editors express
  it; any future editor adapter must either translate it or fail closed.
- The Claude guard gains a third mode and a new test block. The OpenCode adapter
  gains a V1 and V2 branch and a real-editor verification step.
- The change is process and permission only; no runtime component is added.

## Verification

- `tests/test_adapters.py`: loader rejection, OpenCode V1 and V2 MCP rules,
  Claude hook translation, read-only agent allowlists.
- `tests/test_claude_sync.sh`: generated MCP hooks and guard allow/deny tests.
- `opencode --standalone debug agents` against an isolated config shows the
  researcher's `mide-memory_*` deny and the read-tool allows.
- Full test suite plus `bash -n scripts/mide`.

## Links

- `agents/architect.md`, `agents/explorer.md`, `agents/researcher.md`,
  `agents/reviewer.md`, `agents/security.md`, `agents/tester.md`
- `adapters/common.py`
- `adapters/opencode/adapter.py`
- `adapters/claude/adapter.py`
- `adapters/claude/hooks/mide_guard.py`
