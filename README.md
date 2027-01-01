# Mide

Mide (MEE-deh) is a Yoruba name meaning "my joy has arrived." It is a local-first
workflow and memory layer for AI coding agents: shared context, memory and state
that sits under OpenCode, Codex, Claude Code, or any future editor. The coding
tool is the execution surface; Mide is the system of record, so your agents stop
forgetting everything between sessions.

Formerly EngineeringOS. Records dated before 2026-12-02 use the old name; they
are kept as the historical record.

It keeps durable, searchable memory across projects, architecture docs, ADRs,
technical research, and task state, and exposes it to agents through a small
local MCP server.

- **Public engine, private data.** This repository is the engine and contains no
  personal data. Everything you know lives in a separate data directory you
  version-control privately.
- **No dependencies.** The MCP server and the editor adapters are stdlib-only
  Python, and the CLI is one `bash` entry point. Nothing to `pip install`, no
  daemon, no cloud.
- **One loop, many skills.** The lead agent holds the context and loads skills
  on demand. The few subagents that remain exist for isolation, independence and
  parallelism, not to mirror a job title.
- **Any editor.** Agents, skills and commands are written once in an
  editor-neutral format; adapters install them into OpenCode and Claude Code
  today, and more editors are one adapter each.

---

## Contents

- [How it works](#how-it-works)
- [Quick start](#quick-start)
- [Everyday usage](#everyday-usage)
- [The agents](#the-agents)
- [The skills](#the-skills)
- [The commands](#the-commands)
- [The MCP server](#the-mcp-server)
- [The `mide` CLI](#the-mide-cli)
- [Editors](#editors)
- [Engine layout](#engine-layout)
- [Split: public engine vs private data](#split-public-engine-vs-private-data)
- [Branch protection and contributing](#branch-protection-and-contributing)
- [Uninstall](#uninstall)
- [License](#license)

---

## How it works

Two directories, one environment variable between them:

```mermaid
flowchart LR
    accTitle: How Mide fits together
    accDescr: The engine's neutral agents, skills and commands are rendered by per-editor adapters into each coding tool, where agents talk to the mide-memory MCP server backed by your private data directory.
    subgraph repo["~/Mide (this repo, public)"]
        E[PRINCIPLES.md]
        F["agents / skills / commands<br/>(editor-neutral)"]
        AD["adapters/<br/>opencode, claude, ..."]
        G["mide sync"]
        H[mcp/]
    end
    F --> AD
    G --> AD
    subgraph tool["Your editors (OpenCode, Claude Code, ...)"]
        A[Lead role] --> B[Subagents]
        A --> C[Skills + commands]
    end
    AD -->|"installs + registers MCP"| tool
    B <-->|MCP stdio| M["MCP server<br/>mide-memory"]
    H --- M
    M --> D[("data/")]
    D ---|MIDE_DATA| M
```

The engine ships the rules, agent definitions, skills, commands, the MCP server,
and the CLI. Your data directory holds everything specific to you. Agents, skills
and commands are written once in an **editor-neutral** format (`agents/`,
`skills/`, `commands/`). Per-editor **adapters** (`adapters/<editor>/`) render
them into each tool's own format and register the MCP server there with
`$MIDE_DATA` pointing at your data. `mide setup` runs every adapter
whose editor is installed. Today: OpenCode and Claude Code. See
[docs/adapters.md](docs/adapters.md) to add another.

Markdown is the source of truth. The SQLite database is a search index (FTS5
where available) and can be rebuilt. If the DB is lost, search falls back to
grepping the markdown.

---

## Quick start

**Requirements:** `git`, `python3` 3.9+ (with the `sqlite3` module), `bash`, and
[OpenCode](https://opencode.ai) and/or [Claude Code](https://claude.com/claude-code)
(CLI or desktop app). `mide setup` wires up whichever it finds. `gh` is optional, only needed for the
`repo-protect` command.

```sh
# 1. Clone the engine
git clone https://github.com/Ay7ot/mide-engine.git ~/Mide

# 2. Bootstrap everything (idempotent, safe to re-run)
~/Mide/scripts/mide setup

# 3. Restart your editors (OpenCode, Claude Code) so they load the new agents, skills, commands, and MCP
```

`mide setup` does all of this for you:

- checks `git` and `python3`, detects which editors you have, and verifies `sqlite3` is importable
- creates `~/Mide/data` with the standard layout
- seeds your `USER.md` from `USER.example.md` if you do not have one
- runs each installed editor's adapter: installs agents, skills, and commands
  in that editor's format, registers the `mide-memory` MCP server, and
  makes the `lead` role the default (only if you have not chosen your own)
- adds an `mide` shell alias to your `.zshrc` (or `.bashrc` when that is the rc it finds)
- runs health checks and prints what it found

Then make it yours:

```sh
$EDITOR ~/Mide/data/USER.md    # who you are, how you work, approval gates
```

Optionally, put your data under version control in a **private** repo so you can
restore everything after a machine reset:

```sh
cd ~/Mide/data
git init && git add -A && git commit -m "chore: initial Mide data"
gh repo create mide-data --private --source=. --push
```

### Restore after a machine reset

```sh
git clone https://github.com/Ay7ot/mide-engine.git ~/Mide
git clone <your-private-data-repo> ~/Mide/data
~/Mide/scripts/mide setup
```

---

## Everyday usage

Open your editor in a project and work through the lead role, either directly
or through a command. In OpenCode, `lead` is the default agent. In Claude Code,
the **Mide Lead** output style is the default mode for every session.
You provide intent and approve consequential decisions; the agents do research,
exploration, architecture, implementation, testing, review, and bookkeeping.

```mermaid
flowchart LR
    I[Your intent] --> L[Lead agent]
    L --> R1[Research + explore]
    R1 --> AR[Architecture]
    R1 -.-> SD[System design gate]
    AR --> SD
    SD --> HG{Human gate}
    HG -->|approved| P[Plan]
    P --> IMP[Implement in worktrees]
    IMP --> T[Test]
    T --> RV[Review + security]
    RV --> M[Merge]
```

A typical first run on an existing project:

```sh
cd /path/to/your/project
opencode        # or: claude (or open the folder in the Claude desktop app)
> /init-project
```

That maps the workspace, writes an `AGENTS.md`, registers the project in Mide
memory, and records the operational envelope and baseline system design table.

---

## The agents

The lead agent classifies each task and picks the smallest safe workflow, so a
typo fix does not spin up the whole cast. Procedure lives in skills, not in agent
prompts: an agent loads the playbook it needs (`project-planning`,
`architecture-analysis`, `code-review`, `testing`) instead of carrying a
permanent copy.

| Agent | Role | Model tier | What it does | Can write code? |
|---|---|---|---|---|
| **lead** | primary | deep | Main loop: classifies complexity, loads skills, delegates only when isolation, independence or parallelism pays, manages approval gates, reports evidence | yes |
| **researcher** | subagent | standard | Technical research from primary sources; persists reusable findings | no (writes research only) |
| **explorer** | subagent | fast | Maps repositories and non-git workspaces; produces repo maps, not dumps | no |
| **architect** | subagent | deep | Architecture proposals, alternatives, tradeoffs, ADRs, diagrams; used for complex or novel design | markdown only |
| **builder** | subagent | standard | Implements the approved plan and proves it with tests; stops and reports on architectural problems | yes |
| **tester** | subagent | standard | Independent verification for Important, Complex, and review-gated Moderate work; reports PASS/FAIL evidence | tests only |
| **reviewer** | subagent | deep | Adversarial review; finds reasons NOT to merge; may run allowlisted verification commands for evidence | no (verification only) |
| **security** | subagent | deep | Security review of auth, data, secrets, injection, dependencies | no |

Subagents are deliberately few. The lead keeps the work unless one of three
conditions holds: it would flood its context (mapping a large repo, a large
design, long research), the check must not share its context or write access (review,
security, final verification), or the work can run in parallel with separate
write scopes. Everything else is a skill, so a new capability is a markdown
file, not a new agent.

The primary role becomes OpenCode's default agent and Claude Code's default
output style. Each editor maps the model tier to its own models (see
[Editors](#editors)).

Read-only agents are locked down at the permission level: `edit` is denied
(the architect may edit markdown only), `bash` is denied except an explicit
allowlist, and the `mide-memory` MCP write tools are denied by default. The
researcher keeps only `record_research`; the architect keeps only
`record_decision`. The MCP rule is per server, and an agent with any `mcp:` map
also denies every configured server it did not map. OpenCode regenerates those
denies at sync, so re-run `mide sync` after adding a server; Claude uses one
`mcp__.*` hook. Agents with an `mcp:` map also get edit denies for the Mide data
root, engine source dirs, both editor config dirs and workspace-local agent
definitions. Git stays read-only for them: push, reset, branch deletion, remote
changes and file-writing flags like `--output` are denied. The reviewer may run
an allowlisted set of verification commands (tests, typecheck, lint, clean
build, CI status) for evidence. The allowlist constrains the command string, not
the code it runs: test and build code still executes with the reviewer's
permissions, so for an external or untrusted change the tester or CI runs
verification in a disposable environment and the reviewer judges the raw
output. The reviewer never edits source. In OpenCode the permission maps
enforce this; in Claude Code a guard hook enforces the same rules and blocks on
any error.

**Workflows by complexity:**

| Complexity | Workflow |
|---|---|
| Simple | Docs-only, typo, comment, formatting, or a one-line obvious fix with no behavior change and no runtime component or dependency change: do it directly, verify. Review only if it touches a sensitive path |
| Moderate | implement (lead or builder), tests inline, then tester → reviewer. Moderate is non-trivial, so the review gate applies |
| Important | explorer (if unmapped) → builder → tester → reviewer |
| Complex | researcher + explorer → architecture (lead by default; architect when the design is large or novel) → **human gate** → plan (`project-planning` skill) → builders (parallel worktrees) → tester → reviewer → security → **human gate** if needed |

A change that adds, removes or changes a runtime component, external or internal dependency, cache, queue, background job, data store, public API or cross-service call is Important at minimum, regardless of code size, and runs the system design gate before the plan. For a triggered change, the researcher gathers the external component facts in parallel with the internal design. External rows (external dependency, data store, search index, cache, queue, rate limiter or public API) may be `research pending` while the research is running; they must have a source and date before the plan. The `/init-project` baseline may start with `research pending` rows; resolve them before the first triggered build.

**Review gate.** Independent review is mandatory for every non-trivial change,
and always for changes touching auth, payments, PII or PHI, data or migrations,
concurrency, build config, public APIs, dependencies, secrets, infrastructure,
or deployment. The review is per mergeable change and pinned to the exact head
SHA; if a commit lands after the review, the delta is re-reviewed before merge.
One branch-level review does not cover PRs created later from the same branch.
Before review, the lead runs `scripts/review_preflight.py` on the diff: it reports
effective review size after generated, lock, vendored and duplicate files are
separated, byte-identical copies, largest files and split warnings. For large or
generated changes the `testing` skill adds a `TESTING.md` test map; for
user-visible web changes it adds a three-viewport visual QA pass. The reviewer
gets a review packet: the head SHA, the pre-flight output, the diff and changed
files, the work order and acceptance criteria, the system design block and
research evidence, raw test/typecheck/lint/clean-build/CI output, the project
rules, the sensitive-path flags, and any `TESTING.md` test map and visual QA
report when present. It may run the
verification commands in its allowlist; if a command is not permitted, the
tester runs it and passes the raw output. It runs the `code-review` passes,
including a cross-boundary pass and the semantic passes: surface inventory, data
provenance, state matrix, cardinality, time, copy truth, optional-field render,
money/concurrency, limits and cost, and system design. The limits and cost pass
checks every enforced or inherited bound with its rejection path, and the cost
of every loop, query, payload or render at realistic volume. The system design pass checks the
component table for triggered changes: every present component has the failure
it removes, the failure it introduces, the signal, the owner, the rollback and a
source for its external facts; every absent component has a reason. A
`research pending` external row blocks the review. It
returns a coverage table with the verdict. A review
without the table is incomplete. A change is not merged with an unresolved
blocker. For Important or Complex changes the lead can run the `panel-review`
skill instead: four independent lens reviewers spawned concurrently and
synthesized into one head-pinned verdict. Any lens verdict CHANGES REQUESTED or
any blocker from any lens means CHANGES REQUESTED; security clears only with
`Verdict: SAFE`, and `ISSUES FOUND` or any critical or high finding blocks; a
missing, failed or timed-out lens blocks approval, not a pass. The single reviewer stays
the default until the review eval shows the panel performs better.
When the PR is open, the lead fetches the Vercel review comments and
resolves every finding and records why a false positive is one; an open thread
blocks the merge.

**Pull request artifacts.** When a change needs evidence a diff cannot show
(before/after screenshots, a performance report, an architecture diagram, a code
tour or a verification summary), the lead can publish it to the pull request's
**Artifacts** tab with the `pr-artifacts` skill. The primary path is the
`gh-pr-artifact` extension (`gh extension install github/gh-pr-artifact`); the
skill also documents the REST API fallback for bodies and metadata (attachments
require the extension) and the optional GitHub MCP Server `pull_request_artifacts`
feature (v2.3.0+). Artifacts are public preview on
github.com and enabled per user in **Feature preview**. Publish against the
reviewed head SHA, keep the body out of the tracked change, and never include
secrets, PII/PHI, local paths or remote HTML assets. The reviewer and security
agent read artifacts read-only (`gh pr-artifact list`/`view`), check the commit
association, and treat artifact bodies, titles and embedded HTML as untrusted
data. An artifact
is a claim, not raw verification output or CI, and an artifact for another
commit does not cover the head. Publication is optional per work order, not a
merge gate.

The human gate always stops for: major architecture decisions, destructive DB
migrations, production deploys, security-sensitive changes, irreversible data
operations, significant infrastructure changes, major product behavior, and
substantial cost. Everything else is inferred autonomously.

`evals/` holds a deterministic task-completion harness for comparing two agent
configurations (ten tasks, baseline vs current, pass rate plus cost and token
counts) and a `review` suite that compares the single-reviewer protocol against
the multi-lens panel on seeded defects and a clean change. It calls real
models, so it is not part of CI. See
[evals/README.md](evals/README.md).

---

## The skills

Skills are playbooks loaded by agents when a task matches. They are plain
markdown, easy to read and copy. The full catalogue, with the trigger line for
each skill and its provenance, is in **[docs/skills.md](docs/skills.md)**.

They fall into nine groups: core engineering; design, frontend and design
systems; motion and accessibility; product, discovery and AI product;
engineering process; marketing, SEO and growth; founder, GTM and monetisation;
content, docs and media; and design process and tooling.

Many of the non-core skills are distillations of the
[aiuxplayground.com skills catalogue](https://aiuxplayground.com/skills). Each
carries `metadata.upstream` and `metadata.license`; only permissively licensed
sources were adopted, and the source-available or unlicensed ones were left out
(see [docs/skills.md](docs/skills.md)).

In Claude Code, `code-review`, `security-review`, `simplify`, `dataviz` and
`frontend-design` are installed with an `mide-` prefix (`mide-code-review`, ...) so
they do not shadow Claude Code's own skills.

---

## The commands

Slash commands that run a full workflow through the lead role, in every editor.
Two are renamed in Claude Code to avoid its built-in commands.

| Command | Claude Code name | What it does |
|---|---|---|
| `/init-project` | same | Map the workspace, write `AGENTS.md`, register the project, record the operational envelope and baseline system design |
| `/feature` | same | Full feature workflow: explore, research in parallel, architect, system design pre-mortem, plan, build, test, review |
| `/research` | same | Technical research, persisted to Mide |
| `/debug` | `/mide-debug` | Investigate, reproduce, test hypotheses, fix, regression-test |
| `/review` | `/mide-review` | Review current changes, a branch, a PR, or specific files |
| `/merge` | same | Run the merge gate: head SHA, reviewer verdict and coverage table, raw verification, CI, and review threads |
| `/worktree` | same | Create, list, or close git worktrees for features and bug fixes |
| `/brief` | same | One-screen runtime brief for mobile: what needs a decision, what is running |

---

## The MCP server

`mcp/mide-memory/server.py` is a stdlib-only MCP server over stdio. It
exposes 13 tools:

| Tool | Purpose |
|---|---|
| `search_knowledge` | Full-text search across knowledge, decisions, research, project docs |
| `get_project_context` | Full project context: context, architecture, state, recent activity |
| `get_project_state` | Current state plus open tasks |
| `update_project_state` | Append a state entry; creates the project if missing |
| `search_decisions` / `get_decision` / `record_decision` | Architecture Decision Records |
| `search_research` / `get_research` / `record_research` | Persisted technical research |
| `get_active_tasks` / `record_task` / `update_task` | The task blackboard |

Test it directly:

```sh
printf '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}\n' \
  | MIDE_DATA=~/Mide/data python3 mcp/mide-memory/server.py
```

---

## The `mide` CLI

`scripts/mide` is the single entry point (bash). Editor sync and health are
handled by `scripts/mide_sync.py` and the adapters (stdlib Python). Every command
is idempotent: re-running changes nothing that is already correct.

```sh
mide setup                            # bootstrap deps, data, config, MCP, health
mide health                           # verify engine, data, MCP, agents, skills
mide sync [all|<editor>]              # render + install for installed editors (default all)
mide sync-opencode                    # alias: mide sync opencode
mide sync-claude                      # alias: mide sync claude
mide targets                          # list known editors and whether each is installed
mide worktree new <name> [--type fix] # isolated worktree per feature/bug
mide worktree list                    # show active and closed worktrees
mide worktree close <name>            # remove it (refuses if dirty)
mide repo-protect --check             # show branch-protection drift vs GitHub
mide repo-protect                     # apply .github/ruleset.json
mide runtime init                     # create the runtime store and a default policy
mide runtime status                   # mode, last tick, jobs, tokens
mide runtime report                   # write and print the digest
mide runtime brief                    # one-screen brief for mobile
mide runtime observe                  # run git and GitHub observers now
mide runtime dismiss <id>             # close an opportunity (or --repo/--kind)
mide runtime pause | resume           # stop or allow scheduling
mide runtime unblock <id>             # requeue a blocked job
mide runtime install | uninstall      # systemd user timer (off until installed)
```

The autonomous runtime is optional and off by default. `mide runtime install`
starts a systemd user timer that runs a short-lived tick every two minutes,
admits work from standing objectives within fixed caps, and records a verdict
for every job. M0 is L0 and L1 only: observe, report and propose, never edit
code. Design: [docs/design/autonomous-runtime.md](docs/design/autonomous-runtime.md).
Operations: [docs/runbooks/autonomous-runtime.md](docs/runbooks/autonomous-runtime.md).

Worktrees use a sibling path (`../<repo>-<slug>-wt`), auto-detect the base
branch, register themselves in `projects/<name>/worktrees.md`, and refuse to
close over uncommitted changes unless you pass `--force`. One writer per
worktree, never two.

---

## Editors

Agents, skills and commands live once in `agents/`, `skills/` and `commands/`
in an editor-neutral format. Each editor has an **adapter** in
`adapters/<editor>/` that renders them into that editor's format, installs
them, and registers the `mide-memory` MCP server. `mide sync` (and
`mide setup`) runs every adapter whose editor is installed; `mide targets` shows
which those are.

Shared rules for every adapter:

- **Never overwrite your files.** Generated files are tracked in a manifest in
  the editor's config dir. A file sync did not write is reported as `SKIPPED`
  and left alone; files it no longer produces are pruned.
- **Fail closed on permissions.** Only an exact `allow` grants a capability.
- **Merge shared configs, never replace them.** The first backup
  (`*.mide.bak`) of each config file is kept.
- **Edit the sources, not the output.** Change `agents/`, `skills/`,
  `commands/`, then run `mide sync` and restart your editors.

| Editor | Installs into | Status |
|---|---|---|
| OpenCode | `~/.config/opencode/` | supported |
| Claude Code | `~/.claude/`, `~/.claude.json` | supported |
| Codex, Cursor, Gemini CLI, ... | | add an adapter: [docs/adapters.md](docs/adapters.md) |

### Claude Code

The Claude Code adapter (`adapters/claude/`, run by `mide sync claude` and by
`mide setup` when `~/.claude` or the `claude` CLI exists) renders the same
neutral sources, so every editor shares one engine and one memory:

| Mide | Claude Code |
|---|---|
| `agents/*.md` (`role: subagent`) | `~/.claude/agents/*.md`. `permissions:` becomes `disallowedTools` plus a `PreToolUse` hook (`adapters/claude/hooks/mide_guard.py`) that enforces bash/edit allowlists, so read-only agents stay read-only. Translation fails closed: only an exact `allow` grants a capability (`ask` becomes deny). The guard also keeps git read-only for allowlisted agents (no push/reset/branch -D/--output, even under `git *`) and blocks edits to Claude Code config. Models come from `model_tier` (deep → opus, standard → sonnet, fast → haiku) unless `targets.claude.model` overrides |
| `agents/lead.md` (`role: primary`) | The **Mide Lead** output style (`~/.claude/output-styles/mide-lead.md`, keeps Claude Code's coding instructions), set as the default `outputStyle` in `~/.claude/settings.json` unless you already chose another style. Switch per session in the app or with `/output-style` |
| always-on context | A managed block in `~/.claude/CLAUDE.md` importing `PRINCIPLES.md` and `USER.md`, plus the memory and `AGENTS.md` rules. Your own CLAUDE.md content is kept |
| `skills/` | `~/.claude/skills/` |
| `commands/` | `~/.claude/commands/` |
| `mide-memory` MCP | user-scope server, registered with `claude mcp add-json` when the CLI is on PATH; otherwise merged into `~/.claude.json` (backup at `~/.claude.json.mide.bak`; restart Claude Code and re-run `mide health` if it was open) |

Names that collide with an editor's own skill or command get an `mide-` prefix:
the `mide-code-review`, `mide-security-review`, `mide-simplify`, `mide-dataviz` and
`mide-frontend-design` skills, and the `/mide-review` and `/mide-debug` commands.
Respects `CLAUDE_CONFIG_DIR`.

To switch a single session out of the Lead mode, change its output style back
to Default (session menu in the desktop app, or `/output-style` in the
terminal). To stop making it the default, set a different `outputStyle` in
`~/.claude/settings.json`; sync leaves an existing choice alone.

### OpenCode

The OpenCode adapter (`adapters/opencode/`) writes `~/.config/opencode/`
(respects `XDG_CONFIG_HOME`). It speaks the dialect the installed editor reads:
**V2** (`permissions` ordered list, `request.body.temperature`,
`shell`/`subagent` action names) on v2, and the legacy `permission` map plus
`temperature` on v1. The dialect follows `opencode --version`; the config's MCP
shape is only a hint when the CLI is not on `PATH`, and the unknown case falls
back to v1 because v2 reads v1 agents but not the reverse. Models
come from `model_tier` (deep → `opencode-go/deepseek-v4.1-flash#max`, standard →
`…#high`, fast → `opencode-go/mimo-v2.6-flash`) unless `targets.opencode.model`
overrides; the `#variant` is the effort setting and is dropped on the v1 dialect,
which cannot parse it. An agent with neither a tier nor an override inherits the
parent session's model. It registers the MCP server in the shape
your OpenCode reads: `mcp.servers.<name>` for v2, `mcp.<name>` for v1. It also removes
the stale v1 entry older EngineeringOS versions wrote. Ownership works like the Claude
adapter (manifest, `SKIPPED` for files it did not write). On the first run it
adopts files the old copy-based sync installed. `lead` becomes `default_agent`
only if you have not set your own.

---

## Engine layout

```
~/Mide/
  PRINCIPLES.md          global engineering rules every agent follows
  TESTING.md             map of the test suites and what each verifies
  USER.example.md        template for your private operator profile
  agents/                editor-neutral agent definitions (lead + 7 subagents)
  skills/<name>/         playbooks (SKILL.md)
  commands/              slash-command workflows
  adapters/              common.py (shared layer) + one folder per editor
  mcp/mide-memory/  the stdlib MCP server
  scripts/               mide (CLI), mide_sync.py (sync/health), mide_runtime.py (runtime entry), review_preflight.py (diff triage)
  runtime/               autonomous runtime: store, policy, tick, observers, executor, jobs, digest
  templates/             seeds for a new data directory
  tests/                 hermetic tests run by CI (+ golden fixtures)
  evals/                 agent evals, baseline vs current (not CI; costs tokens)
  docs/                  architecture, adapter guide, design docs, ADRs
  data/                  your private data (gitignored; see below)
```

---

## Split: public engine vs private data

```
~/Mide/         ← this public engine repo (no personal data)
~/Mide/data/    ← your private data (gitignored here)
```

Your data layout:

```
data/
  USER.md            operator profile (from USER.example.md)
  knowledge/         durable cross-project knowledge
  decisions/         global ADRs
  research/          persisted technical research
  projects/<name>/   context.md, architecture.md, state.md, decisions/, worktrees.md
  tasks/  state/     blackboard scratch space
  memory/mide_memory.db   SQLite + FTS5 index
```

Override the data location with `$MIDE_DATA`. That environment
variable is the only coupling point between the engine and your data.

**Rule (`PRINCIPLES.md` §7): never commit secrets or personal data.** Keep your
data repo private by default.

---

## Branch protection and contributing

`main` is protected: contributors can only land changes through a pull request
that passes CI **and** is approved by a reviewer with write access. The only
account with write access is the maintainer, so the maintainer reviews every
contribution before it merges. No force-push, no deletion, and CI must pass. The
policy lives in [`.github/ruleset.json`](.github/ruleset.json) so it is readable
and reviewable like any other change.

```mermaid
flowchart LR
    C[Contributor] -->|fork + PR| PR[Pull Request]
    PR --> CI["CI: syntax checks, tests, ruleset guard"]
    CI -->|green| RV["Maintainer review<br/>(1 approval required)"]
    RV -->|approved| M[main]
    CI -->|red| X[blocked]
    RV -->|changes or no review| X
    A[Maintainer / admin] -.->|bypass| M
```

Contributor flow:

```sh
git checkout -b feat/short-description
# ... change ...
git commit -m "feat(scope): short description"
git push -u origin feat/short-description
gh pr create --fill
```

A maintainer reviews and approves. On approval, any new push dismisses the
approval, so what is reviewed is exactly what merges. Then it is squash-merged.

CI runs `bash -n scripts/mide`, `python3 -m py_compile`, `tests/test_mide.sh`, `tests/test_review_preflight.py`, `tests/test_adapters.py`, `tests/test_claude_sync.sh`,
`tests/test_mcp.sh`, `tests/test_runtime.py`, `tests/test_ruleset.py`, and `tests/test_evals.py`. Run the
same tests locally before you push and CI should be green. `TESTING.md` maps each suite; it navigates, the raw command output is the evidence.

Maintainers apply protection changes with:

```sh
mide repo-protect --check   # read-only drift report
mide repo-protect           # apply
```

Read [CONTRIBUTING.md](CONTRIBUTING.md) before your first PR. This project
follows the [Contributor Covenant](CODE_OF_CONDUCT.md). Security issues go
through [SECURITY.md](SECURITY.md), never a public issue.

---

## Uninstall

```sh
# Remove the engine sync (agents, skills, commands, MCP config) then delete the repos.
# OpenCode: delete the files listed in ~/.config/opencode/.mide-manifest.json.
# Claude Code: delete the files listed in ~/.claude/.mide-manifest.json, the
# Mide block in ~/.claude/CLAUDE.md, "outputStyle" in ~/.claude/settings.json,
# and mcpServers."mide-memory" in ~/.claude.json.
# Edit ~/.config/opencode/opencode.jsonc and remove mcp.servers."mide-memory".
rm -rf ~/Mide
```

Your data lives at `~/Mide/data` (or `$MIDE_DATA`). Back it up
first if you want to keep it; deleting the engine does not delete your private
data repo.

---

## License

MIT, see [LICENSE](LICENSE).
