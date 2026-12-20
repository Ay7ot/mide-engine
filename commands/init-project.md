---
description: "Initialize or refresh a project in Mide"
targets:
  opencode:
    agent: lead
    subtask: false
---
Run the project initialization workflow for the current workspace. Works for a git repository OR a non-git folder (including empty folders and workspaces that contain multiple embedded git repos, e.g. a monorepo-of-repos with sibling `*/` subfolders).

## Steps
1. Read `~/Mide/PRINCIPLES.md`, `~/Mide/data/USER.md`, and the project `AGENTS.md` if present.
2. Use the explorer agent to map the workspace (if not already mapped this session):
   - First determine whether the workspace is itself a git repo (`git status` succeeds) or a non-git folder.
   - If it is a git repo: detect the technology stack, architecture, conventions, testing strategy, deployment setup, external services, build/test/lint commands, CI.
   - If it is NOT a git repo: still proceed. Detect embedded git repos (subfolders containing `.git`, e.g. `*/` at depth 1-2), map them individually (stack, entry points, remotes/branches where available), and record the workspace layout (which subfolders are repos vs working docs). Never fail on a non-git workspace and never emit git errors ("fatal: not a git repository") to the user.
   - For an empty folder: map it as empty, note "no code yet", and proceed with registration.
3. Determine the project name: use the workspace folder name unless context indicates otherwise. Check `mide-memory` MCP `get_project_context` to see if already registered.
4. Do NOT overwrite existing documentation without inspection. Read existing docs first; merge and improve, keep what is accurate.
5. Generate or improve `AGENTS.md` in the workspace root covering: project overview, stack, architecture, conventions, testing strategy, build/lint/test commands, key entry points, operational envelope, system design constraints, PR review artifacts (whether the repository uses GitHub pull request artifacts, the publishing path — `gh pr-artifact` extension or REST API per the `pr-artifacts` skill — and the naming and commit-association convention), how to use Mide memory tools, and (for multi-repo workspaces) the repo layout.
6. Register the project in Mide via `mide-memory` MCP:
   - `update_project_state` (project name, state = "Registered during /init-project", status = "active") to create `projects/<name>/context.md`, `architecture.md`, `state.md`.
   - `record_task` (title "Project initialized", project, status "done") to mark registration.
   - If significant architecture was discovered, propose an ADR via `record_decision` (project-scoped) — only after confirming it is accurate and worth persisting.
   - In `context.md`, record the workspace layout explicitly: "Workspace root: <path> — git repo" or "Workspace root: <path> — not a git repo; embedded repos: <list>".
7. Write the operational envelope and the baseline system design table into `projects/<name>/architecture.md`: expected load and growth, latency and availability target, data volume, external dependencies, failure budget, on-call owner, rollback, and the `system-design-review` component check (present/absent/n/a with reasons and sources). For each external component, record a source and date where known. The baseline table may start with `research pending` rows, but resolve them before the first triggered build. Do not invent vendor limits. For a brand-new project with no runtime components, mark the table `n/a` with the reason. If an input is unknown, mark it as an open question; do not invent a number.
8. Identify missing documentation and note it in the project `context.md` under "Missing documentation".
9. Configure relevant skills and note MCP access relevant to the project in `AGENTS.md`. When the workspace has a user interface, load `design-canon` and record the base design defaults (grid, type scale, colour roles, components and states) in `context.md` under Base design; use `create-design-md` when the project keeps a `DESIGN.md`. If the repository is on github.com and uses pull request artifacts, record in `projects/<name>/context.md` whether artifacts are enabled, the publishing path, and any project convention for names and commit association; note that the capability is a public preview enabled per user. Do not invent that a repository has it enabled: verify with `gh pr-artifact --help`/`list` or the REST API and state what was confirmed. Also record existing living artifacts (trackers, dashboards, reference pages refreshed by a routine or live connector) in `context.md` with owner, purpose, source, refresh, last refreshed, freshness limit and stop condition; follow `artifact-lifecycle` and mark unknown fields instead of inventing values.
10. Record initial project state.

## Output
Report to the user: what was created/updated (AGENTS.md, project context, architecture notes, operational envelope, baseline system design table, state), detected stack, discovered conventions and test strategy, missing documentation identified, unknown operational inputs, unsourced or research-pending external rows, and any open questions requiring the user. Do not modify application code.