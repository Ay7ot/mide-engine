#!/usr/bin/env python3
"""Tests for scripts/review_preflight.py.

Hermetic: temporary git repositories only, no network.
Run: python3 tests/test_review_preflight.py
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "review_preflight.py"
passed = 0
failed = 0


def check(desc, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print("  PASS: " + desc)
    else:
        failed += 1
        print("  FAIL: " + desc + (" (" + str(detail) + ")" if detail else ""))


def make_env(home):
    env = dict(os.environ)
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["HOME"] = str(home)
    return env


def git(repo, env, *args, check=True):
    proc = subprocess.run(
        ["git", "-C", str(repo)] + list(args),
        capture_output=True,
        text=True,
        env=env,
    )
    if check and proc.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), proc.stderr))
    return proc


def init_repo(base):
    repo = base / "repo"
    repo.mkdir()
    env = make_env(base / "home")
    (base / "home").mkdir()
    git(repo, env, "init", "-q", "-b", "main")
    git(repo, env, "config", "user.email", "test@example.com")
    git(repo, env, "config", "user.name", "Test")
    return repo, env


def write_lines(path, count, prefix="line"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join("%s %d\n" % (prefix, i) for i in range(count)), encoding="utf-8")


def commit_all(repo, env, message):
    git(repo, env, "add", "-A")
    git(repo, env, "commit", "-q", "-m", message)


def run_preflight(env, *args):
    proc = subprocess.run(
        [sys.executable, str(SCRIPT)] + list(args),
        capture_output=True,
        text=True,
        env=env,
    )
    return proc


def parse_json(proc):
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("bad JSON: %s\nstdout=%s\nstderr=%s" % (exc, proc.stdout, proc.stderr))


print("test_review_preflight: committed range arithmetic")
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    repo, env = init_repo(base)
    write_lines(repo / "old.txt", 1, "old")
    write_lines(repo / "removed.txt", 3, "removed")
    commit_all(repo, env, "base")

    write_lines(repo / "dup1.txt", 10, "same")
    write_lines(repo / "dup2.txt", 10, "same")
    write_lines(repo / "dup3.txt", 10, "same")
    write_lines(repo / "package-lock.json", 20, "lock")
    write_lines(repo / "dist" / "app.min.js", 5, "min")
    write_lines(repo / "vendor" / "v.js", 4, "vendor")
    write_lines(repo / "src" / "app.py", 8, "py")
    write_lines(repo / "docs" / "é space.txt", 2, "doc")
    (repo / "assets").mkdir()
    (repo / "assets" / "logo.bin").write_bytes(b"\x00\x01\x02binary\n")
    git(repo, env, "mv", "old.txt", "new.txt")
    (repo / "removed.txt").unlink()
    commit_all(repo, env, "change")

    proc = run_preflight(
        env, "--repo", str(repo), "--base", "HEAD~1", "--json", "--top", "20"
    )
    check("committed run exits 0", proc.returncode == 0, proc.stderr)
    data = parse_json(proc) if proc.returncode == 0 else {}
    check("files changed counts all changed paths", data.get("files_changed") == 11, data.get("files_changed"))
    check("total lines includes generated, duplicates, deletion and binary zero",
          data.get("total_lines") == 72, data.get("total_lines"))
    check("additions and deletions match", (data.get("additions"), data.get("deletions")) == (69, 3),
          (data.get("additions"), data.get("deletions")))
    check("binary file counted and contributes zero lines",
          data.get("binary_files") == 1 and any(x["path"] == "assets/logo.bin" and x["binary"] for x in data.get("largest", [])),
          data.get("binary_files"))
    check("generated files are classified and excluded",
          data.get("generated_lines_excluded") == 29 and data.get("effective_lines") == 23,
          (data.get("generated_lines_excluded"), data.get("effective_lines")))
    reasons = {x["path"]: x["reason"] for x in data.get("generated", [])}
    check("generated reasons cover lock, minified and vendor",
          reasons.get("package-lock.json") == "lockfile"
          and reasons.get("dist/app.min.js") == "minified or source map"
          and reasons.get("vendor/v.js") == "generated or vendored directory",
          reasons)
    dup_groups = data.get("duplicates", [])
    check("byte-identical copies collapse to one group",
          len(dup_groups) == 1
          and len(dup_groups[0]["files"]) == 3
          and dup_groups[0]["lines_total"] == 30
          and dup_groups[0]["lines_saved"] == 20,
          dup_groups)
    dup_paths = [f["path"] for f in dup_groups[0]["files"]] if dup_groups else []
    check("duplicate group lists every copy sorted", dup_paths == ["dup1.txt", "dup2.txt", "dup3.txt"], dup_paths)
    unicode_entry = next((x for x in data.get("largest", []) if x["path"] == "docs/é space.txt"), None)
    check("unicode and space path parsed with -z", unicode_entry is not None and unicode_entry["lines"] == 2, unicode_entry)
    rename_entry = next((x for x in data.get("largest", []) if x["path"] == "new.txt"), None)
    check("pure rename counts zero lines", rename_entry is not None and rename_entry["lines"] == 0, rename_entry)
    warning_text = " ".join(data.get("warnings", []))
    check("duplicate warning names the savings",
          "duplicate copies" in warning_text and "20 lines saved" in warning_text, data.get("warnings"))
    check("sittings use 200 to 400 lines per sitting",
          data.get("sittings") == {"min": 1, "max": 1, "sitting_lines": 400},
          data.get("sittings"))

    proc = run_preflight(
        env, "--repo", str(repo), "--base", "HEAD~1", "--json",
        "--include-generated", "--top", "5"
    )
    data2 = parse_json(proc)
    check("--include-generated counts generated lines",
          data2.get("effective_lines") == 52 and data2.get("generated_excluded") is False,
          (data2.get("effective_lines"), data2.get("generated_excluded")))

    proc = run_preflight(
        env, "--repo", str(repo), "--base", "HEAD~1", "--json",
        "--max-lines", "20", "--max-files", "10"
    )
    data3 = parse_json(proc)
    checks = " ".join(data3.get("warnings", []))
    check("line threshold warning fires", "Effective diff is 23 lines" in checks, data3.get("warnings"))
    check("file threshold warning fires", "11 files changed" in checks, data3.get("warnings"))

    proc = run_preflight(
        env, "--repo", str(repo), "--base", "HEAD~1", "--fail-on-warn"
    )
    check("--fail-on-warn exits 1 when warnings exist", proc.returncode == 1, proc.returncode)
    check("human output shows duplicate and effective sections",
          "Duplicates: 1 group, 3 files" in proc.stdout
          and "Effective review size: 23 lines" in proc.stdout
          and "Largest files:" in proc.stdout,
          proc.stdout)

    proc = run_preflight(env, "--repo", str(repo), "--json")
    data4 = parse_json(proc)
    check("clean worktree reports no changes",
          proc.returncode == 0 and data4.get("files_changed") == 0 and data4.get("warnings") == [],
          (proc.returncode, data4.get("files_changed"), data4.get("warnings")))

    proc = run_preflight(env, "--repo", str(repo), "--base", "no-such-ref")
    check("invalid base exits 2 with an error", proc.returncode == 2 and "review_preflight" in proc.stderr,
          (proc.returncode, proc.stderr))
    proc = run_preflight(env, "--repo", str(repo), "--head", "HEAD")
    check("--head without --base is rejected", proc.returncode == 2, proc.returncode)


print("test_review_preflight: uncommitted and untracked work")
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    repo, env = init_repo(base)
    write_lines(repo / "tracked.txt", 1, "x")
    commit_all(repo, env, "base")
    write_lines(repo / "tracked.txt", 3, "x")
    write_lines(repo / "u1.txt", 6, "u")
    write_lines(repo / "u2.txt", 6, "u")
    write_lines(repo / "dist" / "gen.min.js", 7, "g")
    proc = run_preflight(env, "--repo", str(repo), "--json", "--top", "20")
    data = parse_json(proc)
    check("uncommitted run exits 0", proc.returncode == 0, proc.stderr)
    check("untracked files are included", data.get("files_changed") == 4, data.get("files_changed"))
    check("modified tracked file uses git diff counts",
          any(x["path"] == "tracked.txt" and x["lines"] == 2 for x in data.get("largest", [])),
          data.get("largest"))
    check("untracked duplicates collapse",
          len(data.get("duplicates", [])) == 1
          and len(data["duplicates"][0]["files"]) == 2
          and data.get("duplicate_lines_saved") == 6,
          data.get("duplicates"))
    check("untracked generated file excluded",
          data.get("generated_lines_excluded") == 7 and data.get("effective_lines") == 8,
          (data.get("generated_lines_excluded"), data.get("effective_lines")))
    check("effective lines exclude generated and duplicate copies",
          data.get("total_lines") == 21, data.get("total_lines"))


print("test_review_preflight: sitting boundaries and pacing")
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    repo, env = init_repo(base)
    write_lines(repo / "base.txt", 1, "base")
    commit_all(repo, env, "base")
    write_lines(repo / "big.txt", 201, "big")
    commit_all(repo, env, "large")
    proc = run_preflight(env, "--repo", str(repo), "--base", "HEAD~1", "--json")
    data = parse_json(proc)
    check("201 effective lines gives 1 at 400 pace and 2 at 200 pace",
          data.get("sittings") == {"min": 1, "max": 2, "sitting_lines": 400},
          data.get("sittings"))
    proc = run_preflight(env, "--repo", str(repo), "--base", "HEAD~1")
    check("human output states both paces instead of 200 to 400 each",
          proc.returncode == 0
          and "at 400 lines per sitting: 1; at 200 lines per sitting: 2" in proc.stdout
          and "lines each" not in proc.stdout,
          proc.stdout)


print("test_review_preflight: read-only refs and hostile paths")
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    repo, env = init_repo(base)
    (repo / "base.txt").write_text("base\n", encoding="utf-8")
    commit_all(repo, env, "base")
    inject = base / "INJECT"
    proc = run_preflight(
        env, "--repo", str(repo), "--base=--output=" + str(inject)
    )
    check("option-like --base is rejected",
          proc.returncode == 2 and "must not start with" in proc.stderr,
          (proc.returncode, proc.stderr))
    check("option-like --base writes nothing",
          not any(p.name.startswith("INJECT") for p in base.iterdir())
          and (repo / "base.txt").read_text(encoding="utf-8") == "base\n",
          list(base.iterdir()))
    proc = run_preflight(env, "--repo", str(repo), "--base", "-x")
    check("leading-dash --base is rejected", proc.returncode == 2, proc.returncode)

    write_lines(repo / "src" / "copy.js", 5, "copy")
    write_lines(repo / "dist" / "copy.js", 5, "copy")
    os.symlink("target.txt", repo / "link")
    os.symlink("a\rb", repo / "crsym")
    bad = os.path.join(os.fsencode(str(repo)), b"bad-\xff-name.txt")
    with open(bad, "wb") as handle:
        handle.write(b"x\n")
    commit_all(repo, env, "edge")

    proc = run_preflight(env, "--repo", str(repo), "--base", "HEAD~1", "--json")
    data = parse_json(proc)
    check("generated/source identical copy is not reported as a duplicate saving",
          data.get("duplicates") == [] and data.get("duplicate_lines_saved") == 0,
          data.get("duplicates"))
    check("source and untracked symlink line counts match",
          any(x["path"] == "src/copy.js" and x["lines"] == 5 for x in data.get("largest", []))
          and any(x["path"] == "link" and x["lines"] == 1 and x["added"] == 1
                  for x in data.get("largest", []))
          and any(x["path"] == "crsym" and x["lines"] == 1 for x in data.get("largest", [])),
          data.get("largest"))
    proc = run_preflight(env, "--repo", str(repo), "--base", "HEAD~1")
    check("human output survives a non-UTF-8 filename",
          proc.returncode == 0 and "bad-" in proc.stdout and "Traceback" not in proc.stderr,
          (proc.returncode, proc.stderr, proc.stdout[-500:]))

    os.symlink("target2.txt", repo / "link2")
    os.symlink("a\rb", repo / "crsym2")
    proc = run_preflight(env, "--repo", str(repo), "--json")
    data = parse_json(proc)
    check("untracked symlink reports one line like a committed symlink",
          proc.returncode == 0
          and any(x["path"] == "link2" and x["lines"] == 1 and x["added"] == 1
                  for x in data.get("largest", []))
          and any(x["path"] == "crsym2" and x["lines"] == 1
                  for x in data.get("largest", [])),
          data.get("largest"))


print("test_review_preflight: staged deletion recreated in the worktree")
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    repo, env = init_repo(base)
    write_lines(repo / "same.txt", 2, "same")
    commit_all(repo, env, "base")
    git(repo, env, "rm", "--cached", "-q", "same.txt")
    proc = run_preflight(env, "--repo", str(repo), "--json")
    data = parse_json(proc)
    check("same path recreated after git rm --cached is not double counted",
          proc.returncode == 0
          and data.get("files_changed") == 0
          and data.get("total_lines") == 0,
          (data.get("files_changed"), data.get("total_lines"), data.get("largest")))

with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    repo, env = init_repo(base)
    (repo / "f.txt").write_text("line1\nline2\n", encoding="utf-8")
    os.symlink("target.txt", repo / "link")
    commit_all(repo, env, "base")
    git(repo, env, "rm", "--cached", "-q", "f.txt", "link")
    (repo / "f.txt").write_text("line1\nchanged\nadded\n", encoding="utf-8")
    proc = run_preflight(env, "--repo", str(repo), "--json", "--top", "20")
    data = parse_json(proc)
    entries = {x["path"]: x for x in data.get("largest", [])}
    check("modified recreation after git rm --cached counts as a modification",
          proc.returncode == 0
          and data.get("files_changed") == 1
          and data.get("additions") == 2
          and data.get("deletions") == 1
          and data.get("total_lines") == 3
          and data.get("effective_lines") == 3
          and entries.get("f.txt", {}).get("status") == "M"
          and entries.get("f.txt", {}).get("lines") == 3,
          (data.get("files_changed"), data.get("additions"),
           data.get("deletions"), entries.get("f.txt")))
    check("unchanged symlink recreation after git rm --cached is not a deletion",
          "link" not in entries and data.get("files_changed") == 1,
          entries.get("link"))


    check("JSON output omits the absolute local repository path", "root" not in data, sorted(data))


print("test_review_preflight: duplicate reporting excludes generated copies")
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    repo, env = init_repo(base)
    write_lines(repo / "base.txt", 1, "base")
    commit_all(repo, env, "base")
    page = "".join("same %d\n" % i for i in range(10))
    (repo / "src").mkdir()
    (repo / "src" / "a.txt").write_text(page, encoding="utf-8")
    (repo / "src" / "b.txt").write_text(page, encoding="utf-8")
    (repo / "dist").mkdir()
    (repo / "dist" / "c.txt").write_text(page, encoding="utf-8")
    commit_all(repo, env, "copies")
    proc = run_preflight(env, "--repo", str(repo), "--base", "HEAD~1", "--json")
    data = parse_json(proc)
    groups = data.get("duplicates", [])
    check("mixed source/generated duplicate group counts only eligible sources",
          len(groups) == 1
          and len(groups[0]["files"]) == 2
          and groups[0]["lines_total"] == 20
          and groups[0]["lines_saved"] == 10
          and data.get("generated_lines_excluded") == 10
          and data.get("effective_lines") == 10,
          (groups, data.get("generated_lines_excluded"), data.get("effective_lines")))
    warning_text = " ".join(data.get("warnings", []))
    check("generated directory heuristic is warned above the fold",
          "generated/vendored directory names" in warning_text, data.get("warnings"))


print("test_review_preflight: explicit --head and pinned commits")
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    repo, env = init_repo(base)
    write_lines(repo / "base.txt", 1, "base")
    commit_all(repo, env, "base")
    git(repo, env, "checkout", "-q", "-b", "feature")
    write_lines(repo / "feature.txt", 5, "feature")
    commit_all(repo, env, "feature")
    feature_sha = git(repo, env, "rev-parse", "HEAD").stdout.strip()
    git(repo, env, "checkout", "-q", "main")
    proc = run_preflight(
        env, "--repo", str(repo), "--base", "main", "--head", "feature", "--json"
    )
    data = parse_json(proc)
    check("--base main --head feature reviews the feature commit, not checked-out HEAD",
          proc.returncode == 0
          and data.get("head") == feature_sha
          and data.get("files_changed") == 1
          and data.get("additions") == 5
          and any(x["path"] == "feature.txt" and x["lines"] == 5 for x in data.get("largest", [])),
          (data.get("head"), data.get("files_changed"), data.get("largest")))


print("test_review_preflight: control characters are escaped in human output")
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    repo, env = init_repo(base)
    write_lines(repo / "base.txt", 1, "base")
    commit_all(repo, env, "base")
    evil = "evil-\x1b[31m-\u202e-\nline.txt"
    (repo / evil).write_text("x\n", encoding="utf-8")
    commit_all(repo, env, "escape")
    proc = run_preflight(env, "--repo", str(repo), "--base", "HEAD~1", "--head", "HEAD")
    check("human output escapes ESC, bidi and newline in paths",
          proc.returncode == 0
          and "\x1b" not in proc.stdout
          and "\u202e" not in proc.stdout
          and "\\x1b" in proc.stdout
          and "\\u202e" in proc.stdout
          and "\\nline.txt" in proc.stdout,
          (proc.returncode, proc.stderr, proc.stdout))


print("test_review_preflight: autocrlf staged deletion recreation")
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    repo, env = init_repo(base)
    git(repo, env, "config", "core.autocrlf", "true")
    (repo / "f.txt").write_bytes(b"line1\r\nline2\r\n")
    commit_all(repo, env, "base")
    git(repo, env, "rm", "--cached", "-q", "f.txt")
    proc = run_preflight(env, "--repo", str(repo), "--json")
    data = parse_json(proc)
    check("unchanged CRLF file after git rm --cached is not a modification",
          proc.returncode == 0
          and data.get("files_changed") == 0
          and data.get("effective_lines") == 0,
          (data.get("files_changed"), data.get("effective_lines"), data.get("largest")))
    (repo / "f.txt").write_bytes(b"line1\r\nchanged\r\nadded\r\n")
    proc = run_preflight(env, "--repo", str(repo), "--json")
    data = parse_json(proc)
    entries = {x["path"]: x for x in data.get("largest", [])}
    check("modified CRLF recreation uses git-normalized line counts",
          proc.returncode == 0
          and data.get("files_changed") == 1
          and data.get("additions") == 2
          and data.get("deletions") == 1
          and entries.get("f.txt", {}).get("status") == "M",
          (data.get("additions"), data.get("deletions"), entries.get("f.txt")))


print("test_review_preflight: no commits")
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    repo, env = init_repo(base)
    proc = run_preflight(env, "--repo", str(repo))
    check("unborn HEAD exits 2 with an error", proc.returncode == 2 and "review_preflight" in proc.stderr,
          (proc.returncode, proc.stderr))


print("\n%d passed, %d failed" % (passed, failed))
sys.exit(0 if failed == 0 else 1)
