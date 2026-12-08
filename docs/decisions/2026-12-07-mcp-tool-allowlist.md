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
translation. The shape is per server. An agent that declares any `mcp:` map
also denies every configured MCP server it did not map. OpenCode adds a
`<server>_*` deny for each configured server; Claude uses one `mcp__.*` hook
whose allowlist contains only the mapped tools. The current read-only agents
map `mide-memory`; any other server is denied until the operator maps it.

## Decision

1. Add a neutral permission capability:
   `"mcp:<server>": {"*": "deny", "<tool>": "allow"}`. The `"*"` default must be
   `"deny"`; tool effects must be `allow` or `deny`; `ask` is rejected. Server
   and tool names are literal lowercase letters, digits, `_` and `-`; server
   names may also contain `.` and may start with a digit; tool names start with
   a letter; wildcards, `:`,
   empty names and `mcp:` maps on primary agents are rejected. This is a
   fail-closed, per-server allowlist.
2. OpenCode V2 renders `<server>_*` deny plus `<server>_<tool>` allow rules, in
   that order. OpenCode V1 renders the same keys in the `permission` map. The
   real `opencode --standalone debug agents` output confirms the V2 rules.
3. Claude Code gets a `PreToolUse` hook on `mcp__.*` with a new guard mode:
   `mide_guard.py mcp --allow <tool>... --deny <tool>...`. The guard denies any
   tool that is not in the allowlist, and any deny wins. An empty allowlist
   denies every MCP tool.
4. The read-only agents restrict the `mide-memory` server:
   - researcher: all MCP read tools plus `record_research`.
   - architect: all MCP read tools plus `record_decision`.
   - explorer, reviewer, security, tester: all MCP read tools only.
   - builder and lead keep full MCP access.
   An agent with any `mcp:` map denies every configured MCP server it did not
   map. OpenCode adds `<server>_*` deny for each configured server; Claude's
   `mcp__.*` hook covers every server. Re-run `mide sync` after adding a server
   so OpenCode regenerates the configured-server denies.
5. Agents that opt into the MCP allowlist also get edit denies for the data root,
   the engine source dirs (`agents`, `adapters`, `skills`, `commands`,
   `PRINCIPLES.md`), both editor config dirs and workspace-local agent
   definitions (`.claude/agents`, `.opencode/agents`, `.opencode/agent`). The
   Claude guard casefolds deny globs and protect prefixes, because macOS APFS is
   case-insensitive by default. This closes the OpenCode architect
   direct-markdown path and the cross-editor self-definition path. Workspace
   settings files outside the agent dirs remain writable; that is a documented
   limit.
6. The Claude guard is installed into the Claude config at
   `hooks/mide_guard.py` and the generated hooks reference that path. If the
   path exists but Mide does not own it, sync fails closed.
7. `targets.<editor>` rejects protocol keys (`permission`, `permissions`,
   `tools`, `mode`, `name`, `description`, `role`, `prompt`, `system`, `hooks`,
   `disallowedTools`, `allowedTools`, `toolSettings`; the set lives in
   `TARGET_FORBIDDEN`), so it cannot carry an unvalidated permission map.
8. Claude Agent frontmatter gets the matching hook; OpenCode gets the matching
   permission rules. Both adapters fail closed if the source shape is wrong.
9. Tests cover the loader rejection, the V1 and V2 translation, the global
   server deny, the protected edit paths, the Claude hook and guard allowlist,
   the installed guard, the target-key rejection, and the generated agents in
   both editors.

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

- The read-only agents lose the `mide-memory` MCP write tools at the permission
  layer. The researcher keeps only `record_research`; the architect keeps only
  `record_decision`. Other configured MCP servers are denied for those agents
  until the operator adds a map. OpenCode needs a re-sync after a new server is
  added; Claude's `mcp__.*` hook covers it at call time.
- The lead and builder keep full MCP access because they own state and task
  updates.
- Agents that opt into the MCP allowlist also lose direct edit access to the
  Mide data root, engine source dirs and both editor config dirs in both
  editors.
- The neutral source gains one capability syntax. Both supported editors express
  it; any future editor adapter must either translate it or fail closed.
- The Claude guard gains a third mode, an installed copy under the Claude config,
  and a new test block. The OpenCode adapter gains V1 and V2 branches, a
  configured-server deny, protected edit paths and a real-editor verification
  step.
- The change is process and permission only; no runtime component is added.

## Follow-ups

- OpenCode enumerates the MCP servers present at sync time. A server added after
  the last sync is not denied until the next `mide sync`; the docs say to re-run
  sync after adding a server. Claude's `mcp__.*` hook covers it immediately.
  Servers supplied by a config layer `mide sync` does not read are not enumerated.
- OpenCode's own path matching is the editor's. Live check (OpenCode v2.4.3,
  2026-12-08): the architect was refused on an absolute workspace path, a
  mixed-case `.CLAUDE` path, a relative `.claude/agents` path, and the
  `.opencode/agents` and `.opencode/agent` paths. The refusal is the evidence;
  the matching mechanism is not asserted.
- The guard's allow matching is case-sensitive and not unicode-normalized while
  deny and protect are. On a case-insensitive volume a case-varied allowed path
  is over-blocked, never under-blocked. Scoped allow globs must match the raw,
  absolute and resolved forms, so prefer `*.md` or absolute patterns.
- The tester keeps full shell and task access. Its edit is limited by the
  protect list, but shell can still write those paths. Its MCP allowlist is a
  boundary on the MCP channel, not on shell or subagents. That is pre-existing
  and outside this change.
- A forced tool-call harness in each editor is still open. The manual runbook is
  `docs/runbooks/mcp-boundary-live-test.md`; it records the resolved rules, a
  model refusal and the guard tests. The model refusal is not a forced call.
- Workspace-local agent definitions are now denied by glob in both editors.
  Workspace editor settings files (for example `.claude/settings.local.json`)
  are not protected; they are outside the agent-definition path.
- The installed guard is byte-compared by `mide health` against the engine copy.
  A shell-capable agent can still tamper with it; the check detects, it does not
  prevent. It covers the guard file only, not the generated agent files.
- The guard's path checks are path-based. A hard link to a protected file has a
  different path and resolves to itself, so an edit through the link is not
  blocked. Creating one requires shell access, which among MCP-gated agents only
  the shell-capable tester has; its shell trust is already recorded. A TOCTOU
  window remains between the guard's resolution and the write.
- `targets.<editor>` is a denylist in front of the editor frontmatter merge.
  Extend `TARGET_FORBIDDEN` when the editor adds an agent key.
- The tester's shell can overwrite the installed Claude guard. That is
  consistent with its existing shell access, but the guard is in its shell
  scope; name it when reviewing tester trust.

## Verification

- `tests/test_adapters.py`: loader rejection of scalar, `ask`, wildcard or
  invalid names, primary agents and editor protocol keys in `targets`; OpenCode
  V1 and V2 MCP rules; a second server; the configured-server deny; protected
  edit paths; Claude hook translation; read-only agent allowlists; builder and
  lead unrestricted.
- `tests/test_claude_sync.sh`: generated MCP hooks for all read-only agents, the
  installed guard path, and guard allow, deny-wins, empty-allowlist,
  malformed-input and unknown-server tests.
- `opencode --standalone debug agents` against an isolated config shows the
  researcher's `mide-memory_*` deny, the read-tool allows, a synthetic
  `github_*` deny and the data-root edit deny.
- `docs/runbooks/mcp-boundary-live-test.md`: the manual live test and the
  OpenCode model-refusal observation.
- Full test suite plus `bash -n scripts/mide`.

## Links

- `agents/architect.md`, `agents/explorer.md`, `agents/researcher.md`,
  `agents/reviewer.md`, `agents/security.md`, `agents/tester.md`
- `adapters/common.py`
- `adapters/opencode/adapter.py`
- `adapters/claude/adapter.py`
- `adapters/claude/hooks/mide_guard.py`
