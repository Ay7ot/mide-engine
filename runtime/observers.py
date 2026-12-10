"""Observers: turn repository and GitHub state into opportunities.

Deterministic rules only, no model call. An observer failure is an event and
must never resolve an opportunity: a blind observer is not evidence that the
condition is gone. GitHub is polled through the `gh` CLI at a slower interval
than git because it is a network call with a rate limit.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import time
from datetime import datetime, timezone
from urllib.parse import urlparse

GIT_INTERVAL = 120
GITHUB_INTERVAL = 900
RESOLVE_TTL = 21600
GIT_KINDS = ("dirty-tree", "behind-remote", "detached-head")
PR_LIMIT = 100


def _run(cmd, cwd=None, timeout=15, env=None, deadline=None):
    if deadline is not None:
        timeout = max(1, min(timeout, deadline - time.time()))
    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
            env=env,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 127, "", str(exc)


def _git_env():
    return dict(os.environ, GIT_OPTIONAL_LOCKS="0")


def _repo_name(repo):
    return os.path.basename(repo.rstrip("/")) or repo


def _is_github_remote(remote):
    if remote.startswith("git@github.com:"):
        return True
    if "://" in remote:
        host = (urlparse(remote).hostname or "").lower()
        return host in ("github.com", "www.github.com")
    return False


def score(finding):
    return (
        float(finding["impact"])
        * float(finding["urgency"])
        * float(finding["confidence"])
        / max(float(finding["cost"]), 1.0)
    )


def _age_hours(iso):
    if not iso:
        return 0.0
    try:
        then = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        if then.tzinfo is None:
            then = then.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - then).total_seconds() / 3600.0
    except (ValueError, TypeError):
        return 0.0


def observe_git(repo, deadline=None):
    findings = []
    name = _repo_name(repo)
    env = _git_env()
    code, _, err = _run(["git", "-C", repo, "rev-parse", "--git-dir"], env=env, deadline=deadline)
    if code != 0:
        raise RuntimeError("not a git repository: %s (%s)" % (repo, err or "unknown"))

    code, out, err = _run(["git", "-C", repo, "status", "--porcelain"], env=env, deadline=deadline)
    if code != 0:
        raise RuntimeError("git status failed: %s" % (err or code))
    if out:
        digest = hashlib.sha1(out.encode("utf-8")).hexdigest()[:12]
        findings.append(
            {
                "kind": "dirty-tree",
                "fingerprint": "dirty:%s:%s" % (repo, digest),
                "title": "Uncommitted changes in %s" % name,
                "detail": out[:2000],
                "impact": 1,
                "urgency": 1,
                "confidence": 1.0,
                "cost": 1,
            }
        )

    code, out, _ = _run(["git", "-C", repo, "rev-list", "--count", "HEAD..@{u}"], env=env, deadline=deadline)
    if code == 0 and out.isdigit() and int(out) > 0:
        code_b, branch, _ = _run(["git", "-C", repo, "rev-parse", "--abbrev-ref", "HEAD"], env=env, deadline=deadline)
        branch = branch if code_b == 0 else "HEAD"
        findings.append(
            {
                "kind": "behind-remote",
                "fingerprint": "behind:%s:%s" % (repo, branch),
                "title": "%s is %s commit(s) behind upstream" % (name, out),
                "detail": "branch %s" % branch,
                "impact": 2,
                "urgency": 2,
                "confidence": 1.0,
                "cost": 1,
            }
        )

    code, out, _ = _run(["git", "-C", repo, "rev-parse", "--abbrev-ref", "HEAD"], env=env, deadline=deadline)
    if code == 0 and out == "HEAD":
        findings.append(
            {
                "kind": "detached-head",
                "fingerprint": "detached:%s" % repo,
                "title": "%s is on a detached HEAD" % name,
                "detail": "",
                "impact": 1,
                "urgency": 1,
                "confidence": 1.0,
                "cost": 1,
            }
        )
    return findings


def observe_github(repo, gh_bin="gh", deadline=None):
    findings = []
    name = _repo_name(repo)
    code, out, err = _run(["git", "-C", repo, "remote", "get-url", "origin"], env=_git_env(), deadline=deadline)
    if code != 0:
        raise RuntimeError("no origin remote: %s" % (err or repo))
    remote = out.strip()
    if not _is_github_remote(remote):
        raise RuntimeError("origin is not github.com")

    code, out, err = _run(
        [gh_bin, "repo", "view", "--json", "nameWithOwner,defaultBranchRef"], cwd=repo, deadline=deadline
    )
    if code != 0:
        raise RuntimeError("gh repo view failed: %s" % (err or out or "unknown"))
    info = json.loads(out)
    default = (info.get("defaultBranchRef") or {}).get("name") or "main"

    code, out, err = _run(
        [
            gh_bin,
            "run",
            "list",
            "--branch",
            default,
            "--limit",
            "5",
            "--json",
            "conclusion,headSha,createdAt,url",
        ],
        cwd=repo,
        deadline=deadline,
    )
    if code != 0:
        raise RuntimeError("gh run list failed: %s" % (err or out or "unknown"))
    runs = json.loads(out) if out else []
    run = next((item for item in runs if item.get("conclusion")), None)
    if run is not None and run.get("conclusion") == "failure":
        sha = run.get("headSha") or "unknown"
        findings.append(
            {
                "kind": "ci-red",
                "fingerprint": "ci-red:%s:%s" % (repo, sha),
                "title": "CI failing on %s (%s)" % (default, name),
                "detail": run.get("url") or "",
                "impact": 4,
                "urgency": 4,
                "confidence": 0.9,
                "cost": 1,
                "age_seconds": int(_age_hours(run.get("createdAt")) * 3600),
            }
        )

    code, out, err = _run(
        [
            gh_bin,
            "pr",
            "list",
            "--state",
            "open",
            "--limit",
            str(PR_LIMIT),
            "--json",
            "number,title,isDraft,reviewDecision,mergeable,createdAt,url",
        ],
        cwd=repo,
        deadline=deadline,
    )
    if code != 0:
        raise RuntimeError("gh pr list failed: %s" % (err or out or "unknown"))
    prs = json.loads(out) if out else []
    truncated = len(prs) >= PR_LIMIT
    for pr in prs:
        number = pr.get("number")
        # GitHub computes mergeability asynchronously; UNKNOWN is not a conflict.
        if pr.get("mergeable") == "CONFLICTING":
            findings.append(
                {
                    "kind": "pr-conflict",
                    "fingerprint": "pr-conflict:%s:%s" % (repo, number),
                    "title": "PR #%s has conflicts (%s)" % (number, name),
                    "detail": pr.get("title") or "",
                    "impact": 3,
                    "urgency": 3,
                    "confidence": 0.9,
                    "cost": 1,
                    "age_seconds": int(_age_hours(pr.get("createdAt")) * 3600),
                }
            )
        waiting = not pr.get("isDraft") and pr.get("reviewDecision") == "REVIEW_REQUIRED"
        if waiting and _age_hours(pr.get("createdAt")) >= 24:
            findings.append(
                {
                    "kind": "pr-waiting",
                    "fingerprint": "pr-waiting:%s:%s" % (repo, number),
                    "title": "PR #%s waiting for review (%s)" % (number, name),
                    "detail": pr.get("title") or "",
                    "impact": 2,
                    "urgency": 2,
                    "confidence": 0.9,
                    "cost": 1,
                    "age_seconds": int(_age_hours(pr.get("createdAt")) * 3600),
                }
            )
    return findings, truncated


def repos_for(objective):
    repos = list(objective.get("repos") or [])
    for entry in objective.get("schedule") or []:
        repo = entry.get("repo")
        if repo and repo not in repos:
            repos.append(repo)
    return repos


def _record(store, objective, repo, findings, kinds, ts, result, resolve=True):
    seen = set()
    for finding in findings:
        store.upsert_opportunity(
            objective,
            repo,
            finding["kind"],
            finding["fingerprint"],
            finding["title"],
            finding["detail"],
            score(finding),
            age_seconds=finding.get("age_seconds", 0),
        )
        seen.add(finding["fingerprint"])
    result["opportunities"] += len(findings)
    if resolve:
        result["resolved"] += store.resolve_stale(repo, kinds, seen, ts, RESOLVE_TTL)


def observe(store, policy, ts, force=False, gh_bin=None, budget_seconds=90):
    gh_bin = gh_bin or "gh"
    deadline = time.time() + budget_seconds
    result = {"git": 0, "github": 0, "opportunities": 0, "resolved": 0, "errors": []}
    for objective in policy["objectives"]:
        if objective["status"] != "active":
            continue
        for repo in repos_for(objective):
            if time.time() >= deadline:
                result["errors"].append({"source": "budget", "error": "observation budget exhausted"})
                store.event("observer.error", "budget", {"repo": repo})
                return result

            git_source = "git:%s" % repo
            if force or store.observer_due(git_source, GIT_INTERVAL, ts):
                try:
                    findings = observe_git(repo, deadline=deadline)
                except Exception as exc:
                    result["errors"].append({"source": git_source, "error": str(exc)})
                    store.event("observer.error", "git", {"repo": repo, "error": str(exc)})
                    store.mark_observed(git_source, ts)
                else:
                    store.mark_observed(git_source, ts)
                    try:
                        _record(store, objective["name"], repo, findings, GIT_KINDS, ts, result)
                    except Exception as exc:
                        result["errors"].append({"source": "store:%s" % repo, "error": str(exc)})
                        store.event("observer.error", "store", {"repo": repo, "error": str(exc)})
                    result["git"] += 1

            github_source = "github:%s" % repo
            if force or store.observer_due(github_source, GITHUB_INTERVAL, ts):
                try:
                    findings, truncated = observe_github(repo, gh_bin=gh_bin, deadline=deadline)
                except Exception as exc:
                    result["errors"].append({"source": github_source, "error": str(exc)})
                    store.event("observer.error", "github", {"repo": repo, "error": str(exc)})
                    store.mark_observed(github_source, ts)
                    continue
                store.mark_observed(github_source, ts)
                if truncated:
                    store.event("observer.truncated", "github", {"repo": repo, "limit": PR_LIMIT})
                ci_findings = [finding for finding in findings if finding["kind"] == "ci-red"]
                pr_findings = [finding for finding in findings if finding["kind"] != "ci-red"]
                try:
                    # The run list is complete even when the PR page is full.
                    _record(store, objective["name"], repo, ci_findings, ("ci-red",), ts, result)
                    # A truncated page cannot prove absence, so resolve nothing
                    # for the PR kinds.
                    _record(
                        store,
                        objective["name"],
                        repo,
                        pr_findings,
                        ("pr-waiting", "pr-conflict"),
                        ts,
                        result,
                        resolve=not truncated,
                    )
                except Exception as exc:
                    result["errors"].append({"source": "store:%s" % repo, "error": str(exc)})
                    store.event("observer.error", "store", {"repo": repo, "error": str(exc)})
                result["github"] += 1
    return result
