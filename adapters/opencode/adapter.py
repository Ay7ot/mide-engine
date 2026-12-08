"""OpenCode adapter: neutral source -> ~/.config/opencode.

Renders agents/commands/skills in OpenCode's frontmatter dialect and registers
the mide-memory MCP in the config shape the installed OpenCode reads
(v2: mcp.servers.<name>; v1: mcp.<name>).
"""
import re
import shutil
import subprocess
from pathlib import Path

from adapters.common import (LEGACY_MCP_NAME, MCP_NAME, MCP_SERVER_RE, MCP_TOOL_RE,
                             TARGET_FORBIDDEN, WORKSPACE_AGENT_DENY, Writer,
                             atomic_write_json, load_json, log, render_frontmatter)

NAME = "opencode"
CONFIG_FILE = "opencode.jsonc"

# Neutral model tiers -> OpenCode `provider/model[#variant]` selectors. The
# variant is the model's effort setting, so a tier can buy more thinking without
# buying a different vendor. It is emitted only for V2 agents: V1 parses agents
# through a compatibility loader that silently drops `#variant` (measured with
# `opencode debug agents`, 2026-10-21), so render_agent strips it there. Override
# per agent with `targets.opencode.model`; an agent with no tier and no override
# inherits the parent session's model, which is OpenCode's own default.
TIER_MODELS = {
    "deep": "opencode-go/deepseek-v4.1-flash#max",
    "standard": "opencode-go/deepseek-v4.1-flash#high",
    "fast": "opencode-go/mimo-v2.6-flash",
}


def config_dir(ctx):
    xdg = ctx.env.get("XDG_CONFIG_HOME")
    return Path(xdg) / "opencode" if xdg else ctx.home / ".config" / "opencode"


def detect(ctx):
    return bool(shutil.which("opencode")) or config_dir(ctx).is_dir()


# --- rendering ------------------------------------------------------------------

# V2 renamed two permission actions. Everything else keeps its name.
V2_ACTIONS = {"bash": "shell", "task": "subagent"}
# Actions V2 has no tool for: emitting them would be rules that can never match.
V2_RETIRED_ACTIONS = {"todowrite", "list"}
# OpenCode prepends a base policy that asks before reading `.env` files. Agent
# rules are appended after it and win, so a blanket `read: allow` would silently
# remove that prompt. Re-state the policy last, in the editor's own shape.
ENV_POLICY = (("*.env", "ask"), ("*.env.*", "ask"), ("*.env.example", "allow"))


def env_policy(permissions):
    """Rules that keep OpenCode's `.env` prompt after a blanket read allow.

    Only for the scalar `read: allow` case. An explicit read map is the author's
    decision about which paths to read, and is left alone.
    """
    return list(ENV_POLICY) if permissions.get("read") == "allow" else []


def model_for(agent):
    """Model selector for an agent: explicit target first, then its tier."""
    return agent.target(NAME).get("model") or TIER_MODELS.get(agent.fm.get("model_tier"))


def mcp_rule(server, rule):
    """Validate one mcp:<server> capability and return its (tool, effect) items."""
    if not MCP_SERVER_RE.fullmatch(server):
        raise SystemExit("[mide]   FAIL: invalid MCP server name")
    if not isinstance(rule, dict) or rule.get("*") != "deny":
        raise SystemExit(f"[mide]   FAIL: 'mcp:{server}' must be a map with \"*\": deny")
    items = []
    for tool, eff in rule.items():
        if tool == "*":
            continue
        if not MCP_TOOL_RE.fullmatch(tool):
            raise SystemExit(f"[mide]   FAIL: invalid MCP tool name {tool!r}")
        if eff not in ("allow", "deny"):
            raise SystemExit(f"[mide]   FAIL: 'mcp:{server}' tool effects must be allow or deny")
        items.append((tool, eff))
    return items


def mcp_action(server):
    """OpenCode's MCP action name: non [A-Za-z0-9_-] characters become _."""
    return re.sub(r"[^A-Za-z0-9_-]", "_", server)


def permission_rules(permissions, v2, mcp_servers=(), protect=()):
    """Render the source permission map in the dialect the editor reads.

    v1 keeps the `permission` map (OpenCode resolves it last-match-wins).
    v2 wants an ordered `permissions` list; our maps already put the `"*"`
    default first, so iteration order is the same precedence.

    An agent with any `mcp:` capability also denies every configured MCP server
    it did not map. `protect` adds edit denies for the data root, engine source
    dirs and editor config dirs; pass it only for agents that opt into the MCP
    allowlist. Protect is applied even if the agent did not declare `edit`.
    """
    mcp_caps = [cap for cap in permissions if cap.startswith("mcp:")]
    mapped = {mcp_action(cap.split(":", 1)[1]) for cap in mcp_caps}
    if v2:
        rules = []
        for cap, rule in permissions.items():
            if cap.startswith("mcp:"):
                server = cap.split(":", 1)[1]
                items = mcp_rule(server, rule)
                action_server = mcp_action(server)
                rules.append({"action": f"{action_server}_*", "resource": "*", "effect": "deny"})
                rules.extend({"action": f"{action_server}_{tool}", "resource": "*", "effect": eff}
                             for tool, eff in items)
                continue
            action = V2_ACTIONS.get(cap, cap)
            if action in V2_RETIRED_ACTIONS:
                effects = set(rule.values()) if isinstance(rule, dict) else {rule}
                if effects - {"allow"}:
                    # Dropping a deny would silently widen access; refuse instead.
                    raise SystemExit(f"[mide]   FAIL: '{cap}' is not a V2 action, so its "
                                     f"{sorted(effects - {'allow'})} rule cannot be expressed")
                continue
            if isinstance(rule, dict):
                rules.extend({"action": action, "resource": res, "effect": eff}
                             for res, eff in rule.items())
            else:
                rules.append({"action": action, "resource": "*", "effect": rule})
        if mcp_caps:
            for server in mcp_servers:
                if not server:
                    continue
                action = mcp_action(server)
                if action not in mapped:
                    rules.append({"action": f"{action}_*", "resource": "*", "effect": "deny"})
        if protect:
            for p in protect:
                s = str(p).rstrip("/")
                rules.append({"action": "edit", "resource": s, "effect": "deny"})
                rules.append({"action": "edit", "resource": s + "/*", "effect": "deny"})
            rules.extend({"action": "edit", "resource": g, "effect": "deny"}
                         for g in WORKSPACE_AGENT_DENY)
        rules.extend({"action": "read", "resource": res, "effect": eff}
                     for res, eff in env_policy(permissions))
        if not rules:
            raise SystemExit("[mide]   FAIL: every permission is a retired V2 action; nothing left to emit")
        return rules

    out = {}
    for cap, rule in permissions.items():
        if cap.startswith("mcp:"):
            server = cap.split(":", 1)[1]
            items = mcp_rule(server, rule)
            action_server = mcp_action(server)
            out[f"{action_server}_*"] = "deny"
            for tool, eff in items:
                out[f"{action_server}_{tool}"] = eff
            continue
        if cap == "read" and isinstance(rule, str):
            out[cap] = {"*": rule, **dict(env_policy(permissions))} if env_policy(permissions) else rule
        else:
            out[cap] = rule
    if protect:
        edit = out.get("edit")
        if isinstance(edit, dict):
            e = dict(edit)
        elif isinstance(edit, str):
            e = {"*": edit}
        else:
            e = {}
        for p in protect:
            s = str(p).rstrip("/")
            e[s] = "deny"
            e[s + "/*"] = "deny"
        for g in WORKSPACE_AGENT_DENY:
            e[g] = "deny"
        out["edit"] = e
    if mcp_caps:
        for server in mcp_servers:
            if not server:
                continue
            action = mcp_action(server)
            if action not in mapped:
                out[f"{action}_*"] = "deny"
    return out


def _checked_target(item):
    """Editor settings for an item, rejecting protocol keys (defense in depth)."""
    target = dict(item.target(NAME))
    bad = TARGET_FORBIDDEN & set(target)
    if bad:
        raise SystemExit(f"[mide]   FAIL: targets.{NAME}: keys {sorted(bad)} are not allowed")
    return target


def render_agent(agent, v2, mcp_servers=(), protect=()):
    target = _checked_target(agent)
    fm = {"description": agent.fm["description"], "mode": agent.fm["role"]}
    if v2 and "temperature" in target:
        # V2 shapes this as a request overlay (its runner does not send it yet).
        fm["request"] = {"body": {"temperature": target.pop("temperature")}}
    fm.update(target)
    model = model_for(agent)
    if model:
        # v1's compatibility loader drops `#variant`, so do not ship one there.
        fm["model"] = model if v2 else model.split("#", 1)[0]
    if "permissions" in agent.fm:
        fm["permissions" if v2 else "permission"] = permission_rules(
            agent.fm["permissions"], v2, mcp_servers, protect)
    return render_frontmatter(fm, agent.body)


def render_command(cmd, v2):
    target = _checked_target(cmd)
    if v2 and "subtask" in target:
        # `subtask` is the deprecated V1 alias; V2 wins if both are present.
        target.setdefault("subagent", target.pop("subtask"))
    fm = {"description": cmd.fm["description"]}
    fm.update(target)
    return render_frontmatter(fm, cmd.body)


def render_skill(skill):
    if "targets" not in skill.fm:
        return skill.path.read_bytes()  # byte-identical pass-through
    target = _checked_target(skill)
    fm = {k: v for k, v in skill.fm.items() if k != "targets"}
    fm.update(target)
    return render_frontmatter(fm, skill.body)


# --- MCP --------------------------------------------------------------------------

def _major_version():
    """Major version of the opencode CLI on PATH, or None if unknown.

    Reads only the first non-empty output line (stdout, else stderr) and only a
    full x.y.z version token, so update notices further down cannot mislead it.
    """
    exe = shutil.which("opencode")
    if not exe:
        return None
    try:
        res = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    for stream in (res.stdout, res.stderr):
        lines = [ln for ln in stream.splitlines() if ln.strip()]
        if lines:
            m = re.search(r"(?<![\d.])v?(\d+)\.(\d+)\.(\d+)(?![\d.])", lines[0])
            return int(m.group(1)) if m else None
    return None


def choose_shape(mcp, ctx, version):
    """Return ("v1"|"v2", reason). Prefer what the config already uses."""
    if isinstance(mcp.get("servers"), dict):
        return "v2", "config already uses mcp.servers"
    if version is not None:
        return ("v2" if version >= 2 else "v1"), f"opencode --version major {version}"
    if _ours(mcp.get(MCP_NAME), ctx):
        return "v1", "existing v1 entry and opencode version unknown"
    return "v2", "opencode version unknown (CLI not on PATH); defaulting to current v2 format"


def _ours(entry, ctx):
    """True only for our local Python server entry, not a custom/SSH launcher."""
    if not isinstance(entry, dict):
        return False
    command = entry.get("command")
    if not isinstance(command, list) or len(command) != 2:
        return False
    if not re.fullmatch(r"python(3(\.\d+)?)?", Path(str(command[0])).name):
        return False
    parts = Path(str(command[1])).parts
    return len(parts) >= 3 and parts[-3:] in {
        ("mcp", "engineering-memory", "server.py"),
        ("mcp", "mide-memory", "server.py"),
    }


def _mcp_entry_for(current, legacy, ctx, command, env, timeout):
    """Reuse a custom backend; refresh our own local server entry.

    A rename must not change which backend the operator chose. If the only
    entry is a custom launcher (for example the SSH-backed one), carry it over
    to the new key unchanged. If it is our old local server, replace it with
    the new path and env var.
    """
    if not isinstance(legacy, dict):
        legacy = None
    if not isinstance(current, dict):
        current = None
    if legacy is not None and not _ours(legacy, ctx) and not current:
        entry = dict(legacy)
        entry.pop("name", None)
        entry.setdefault("type", "local")
        return entry, "renamed-custom"
    entry = dict(current) if isinstance(current, dict) else {}
    if _ours(entry, ctx) or not entry:
        entry.update({"type": "local", "command": command, "environment": env})
        entry.setdefault("timeout", timeout)
    else:
        entry.setdefault("type", "local")
    if legacy is not None and _ours(legacy, ctx):
        return entry, "removed-legacy"
    if legacy is not None:
        return entry, "kept-custom-legacy"
    return entry, ""


def _config(ctx):
    """The OpenCode config, validating the shapes we merge into.

    Runs before anything is written, so a broken config aborts the sync instead
    of leaving agents updated and the config untouched.
    """
    path = config_dir(ctx) / CONFIG_FILE
    cfg = load_json(path, jsonc=True)
    mcp = cfg.setdefault("mcp", {})
    if not isinstance(mcp, dict) or not isinstance(mcp.get("servers", {}), dict):
        raise SystemExit(f"[mide]   FAIL: {path}: 'mcp' (or 'mcp.servers') is not an object; not touching it")
    return cfg, mcp


def agent_dialect(ctx, cfg, mcp):
    """'v2' when the installed OpenCode reads V2 agents, else 'v1'.

    Compatibility is one-way: V2 reads V1 agents, V1 cannot read V2
    `permissions` lists. So the detected version wins when known, config shape is
    only a hint, and the unknown case falls back to V1 — the dialect both
    readers understand.
    """
    version = _major_version()
    if version is not None:
        return "v2" if version >= 2 else "v1"
    return "v2" if isinstance(mcp.get("servers"), dict) else "v1"


def configure(ctx, source, cfg, mcp):
    cfg_path = config_dir(ctx) / CONFIG_FILE
    original = repr(cfg)
    shape, reason = choose_shape(mcp, ctx, _major_version())
    log(NAME, f"MCP config shape {shape} ({reason})")
    v2 = shape == "v2"
    command = [ctx.python, str(ctx.server)]
    env = {"MIDE_DATA": str(ctx.data)}
    if v2:
        servers = mcp.setdefault("servers", {})
        legacy_v2 = servers.get(LEGACY_MCP_NAME)
        legacy_v1 = mcp.get(LEGACY_MCP_NAME)
        legacy = legacy_v2 if legacy_v2 is not None else legacy_v1
        entry, action = _mcp_entry_for(servers.get(MCP_NAME), legacy, ctx, command, env,
                                       {"catalog": 10000, "execution": 10000})
        servers[MCP_NAME] = entry
        if legacy_v2 is not None and action in ("renamed-custom", "removed-legacy"):
            del servers[LEGACY_MCP_NAME]
        moved_v1 = legacy_v2 is None and legacy_v1 is not None
        if legacy_v1 is not None and (_ours(legacy_v1, ctx)
                                      or (moved_v1 and action in ("renamed-custom", "removed-legacy"))):
            del mcp[LEGACY_MCP_NAME]
        if _ours(mcp.get(MCP_NAME), ctx):  # stale v1 entry written by an older mide
            del mcp[MCP_NAME]
    else:
        legacy = mcp.get(LEGACY_MCP_NAME)
        entry, action = _mcp_entry_for(mcp.get(MCP_NAME), legacy, ctx, command, env, 10000)
        mcp[MCP_NAME] = entry
        if legacy is not None and action in ("renamed-custom", "removed-legacy"):
            del mcp[LEGACY_MCP_NAME]
    primaries = [a.name for a in source.primary()]
    if primaries:
        cfg.setdefault("default_agent", "lead" if "lead" in primaries else primaries[0])
    if repr(cfg) == original:
        return f"{MCP_NAME} MCP already configured ({'v2' if v2 else 'v1'} shape)"
    atomic_write_json(cfg_path, cfg)
    note = {
        "renamed-custom": f"; renamed custom {LEGACY_MCP_NAME!r} to {MCP_NAME!r}",
        "removed-legacy": f"; removed legacy {LEGACY_MCP_NAME!r}",
        "kept-custom-legacy": f"; left custom {LEGACY_MCP_NAME!r} in place",
    }.get(action, "")
    return (f"configured {MCP_NAME} MCP in {cfg_path} ({'v2' if v2 else 'v1'} shape; "
            f"backup: *.mide.bak){note}")


# --- contract ---------------------------------------------------------------------

def sync(ctx, source):
    root = config_dir(ctx)
    cfg, mcp = _config(ctx)
    v2 = agent_dialect(ctx, cfg, mcp) == "v2"
    log(NAME, f"agents/commands in {'v2' if v2 else 'v1'} dialect")
    if not (root / ".mide-manifest.json").exists() and not (root / ".engineeringos-manifest.json").exists():
        legacy_paths = []
        for sub in ("agents", "skills", "commands"):
            legacy_paths += sorted((root / sub).glob("eos-*"))
        present = [str(p) for p in legacy_paths if p.exists()]
        if present:
            log(NAME, "legacy eos-* files found without a manifest; not pruning them because ownership is unknown: "
                + ", ".join(present))
    w = Writer(root, NAME, adopt_legacy=True)
    if isinstance(mcp.get("servers"), dict):
        servers = [k for k, v in mcp["servers"].items() if isinstance(v, dict)]
    elif isinstance(mcp, dict):
        servers = [k for k, v in mcp.items() if isinstance(v, dict)]
    else:
        servers = []
    claude_dir = Path(ctx.env.get("CLAUDE_CONFIG_DIR") or (ctx.home / ".claude"))
    protect = (ctx.data, ctx.engine / "agents", ctx.engine / "adapters",
               ctx.engine / "skills", ctx.engine / "commands", ctx.engine / "PRINCIPLES.md",
               root, claude_dir)
    for a in source.agents:
        caps = a.fm.get("permissions", {})
        a_protect = protect if any(c.startswith("mcp:") for c in caps) else ()
        w.write(root / "agents" / f"{a.name}.md", render_agent(a, v2, servers, a_protect))
    for c in source.commands:
        w.write(root / "commands" / f"{c.name}.md", render_command(c, v2))
    for s in source.skills:
        w.write(root / "skills" / s.name / "SKILL.md", render_skill(s))
        for rel, f in s.files:
            w.write(root / "skills" / s.name / rel, f.read_bytes())
    w.finish()
    log(NAME, f"{len(source.agents)} agents, {len(source.commands)} commands, {len(source.skills)} skills synced ({w.changed} files changed)")
    log(NAME, configure(ctx, source, cfg, mcp))


def health(ctx, source):
    root = config_dir(ctx)
    if not detect(ctx):
        print("[mide]   OpenCode: not installed")
    names = [a.name for a in source.agents]
    print(f"[mide]   Agents synced:{''.join(' ' + n for n in names if (root / 'agents' / f'{n}.md').is_file())}")
    cfg = {}
    try:
        cfg = load_json(root / CONFIG_FILE, jsonc=True)
    except SystemExit:
        pass
    print(f"[mide]   Default agent: {cfg.get('default_agent') or '(unset)'}")
    cmds = [c.name for c in source.commands]
    print(f"[mide]   Commands synced:{''.join(' ' + n for n in cmds if (root / 'commands' / f'{n}.md').is_file())}")
    print(f"[mide]   Skills dir: {'present' if (root / 'skills').is_dir() else 'missing'}")
    mcp = cfg.get("mcp", {}) if isinstance(cfg.get("mcp"), dict) else {}
    entry = (mcp.get("servers") or {}).get(MCP_NAME) if isinstance(mcp.get("servers"), dict) else None
    shape = "v2"
    if entry is None and isinstance(mcp.get(MCP_NAME), dict):
        entry, shape = mcp[MCP_NAME], "v1"
    stale = isinstance(mcp.get("servers"), dict) and isinstance(mcp.get(MCP_NAME), dict)
    version = _major_version()
    mismatch = version is not None and ((version >= 2) != (shape == "v2"))
    if isinstance(entry, dict) and not _ours(entry, ctx):
        print(f"[mide]   OpenCode MCP: ok ({shape} shape, custom backend)")
    elif _ours(entry, ctx):
        command = entry.get("command") if isinstance(entry, dict) else None
        if not (isinstance(command, list) and len(command) == 2 and Path(str(command[1])).is_file()):
            print("[mide]   OpenCode MCP: configured server path is missing (run 'mide sync opencode')")
            return
        note = " (stale v1 entry present; run mide sync opencode)" if stale else ""
        if mismatch:
            note += f" (WARNING: installed opencode is v{version}; re-run mide sync opencode)"
        print(f"[mide]   OpenCode MCP: ok ({shape} shape){note}")
    else:
        print("[mide]   OpenCode MCP: missing (run 'mide sync opencode')")
