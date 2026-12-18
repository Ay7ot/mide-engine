#!/usr/bin/env python3
"""Read-only diff pre-flight for review.

Answers two questions before a reviewer reads a change:

  1. How large is the change after lockfiles, generated trees and byte-identical
     copies are separated out?
  2. Should it be split or rewritten smaller first?

It uses git and the standard library only. It does not replace the review of
the changed code.
"""

import argparse
import hashlib
import json
import os
import stat
import subprocess
import sys

LOCK_BASENAMES = {
    "package-lock.json",
    "npm-shrinkwrap.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "bun.lock",
    "bun.lockb",
    "cargo.lock",
    "gemfile.lock",
    "poetry.lock",
    "pipfile.lock",
    "uv.lock",
    "composer.lock",
    "go.sum",
    "flake.lock",
    "pubspec.lock",
    "mix.lock",
    "packages.lock.json",
    "gradle.lockfile",
}

GENERATED_DIRS = {
    ".next",
    ".nuxt",
    ".output",
    "__generated__",
    "build",
    "coverage",
    "dist",
    "generated",
    "node_modules",
    "out",
    "target",
    "third-party",
    "third_party",
    "vendor",
}

GENERATED_SUFFIXES = (
    ".generated.js",
    ".generated.ts",
    ".g.dart",
    ".pb.go",
    "_pb2.py",
)


class GitError(RuntimeError):
    pass


def run_git(repo, args):
    env = dict(os.environ)
    env["GIT_OPTIONAL_LOCKS"] = "0"
    proc = subprocess.run(
        ["git", "-C", str(repo)] + list(args),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )
    if proc.returncode != 0:
        detail = proc.stderr.decode("utf-8", "replace").strip()
        raise GitError(detail or "git failed: " + " ".join(args))
    return proc.stdout


def validate_ref(name, value):
    if value is not None and (not value or value.startswith("-")):
        raise GitError("%s must not start with '-' and must not be empty" % name)


def parse_name_status(repo, diff_args):
    raw = run_git(
        repo,
        [
            "--no-pager",
            "diff",
            "--no-ext-diff",
            "--no-textconv",
            "--no-color",
            "--find-renames",
            "--name-status",
            "-z",
        ]
        + diff_args,
    )
    tokens = [os.fsdecode(tok) for tok in raw.split(b"\0") if tok]
    changes = []
    i = 0
    while i < len(tokens):
        status = tokens[i]
        i += 1
        if not status:
            continue
        code = status[0]
        if code in ("R", "C"):
            if i + 1 >= len(tokens):
                raise GitError("could not parse name-status rename entry")
            old_path = tokens[i]
            new_path = tokens[i + 1]
            i += 2
            changes.append(
                {
                    "status": code,
                    "status_raw": status,
                    "old_path": old_path,
                    "path": new_path,
                }
            )
        else:
            path = tokens[i]
            i += 1
            changes.append(
                {
                    "status": code,
                    "status_raw": status,
                    "old_path": None,
                    "path": path,
                }
            )
    return changes


def parse_count(token):
    if token == b"-":
        return None
    try:
        return int(token)
    except ValueError:
        raise GitError("invalid numstat count: " + repr(token))


def parse_numstat(repo, diff_args):
    raw = run_git(
        repo,
        [
            "--no-pager",
            "diff",
            "--no-ext-diff",
            "--no-textconv",
            "--no-color",
            "--find-renames",
            "--numstat",
            "-z",
        ]
        + diff_args,
    )
    tokens = raw.split(b"\0")
    counts = []
    i = 0
    while i < len(tokens):
        token = tokens[i]
        i += 1
        if not token:
            continue
        parts = token.split(b"\t", 2)
        if len(parts) != 3:
            raise GitError("could not parse numstat entry")
        added = parse_count(parts[0])
        deleted = parse_count(parts[1])
        if parts[2] == b"":
            # Rename or copy: old path and new path are the next two fields.
            if i + 1 >= len(tokens):
                raise GitError("could not parse numstat rename entry")
            i += 2
        counts.append((added, deleted))
    return counts


def git_toplevel(repo):
    return os.path.realpath(os.fsdecode(run_git(repo, ["rev-parse", "--show-toplevel"]).strip()))


def git_head_sha(repo, ref="HEAD"):
    sha = run_git(repo, ["rev-parse", "--verify", ref + "^{commit}"])
    return sha.decode("ascii", "replace").strip()


def ls_tree_blobs(repo, ref, paths=None):
    args = ["--literal-pathspecs", "ls-tree", "-r", "-z", ref]
    if paths is not None:
        if not paths:
            return {}
        args += ["--"] + list(paths)
    raw = run_git(repo, args)
    blobs = {}
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        meta, sep, path_bytes = entry.partition(b"\t")
        if not sep:
            continue
        fields = meta.split(b" ")
        if len(fields) < 3:
            continue
        obj = fields[2].decode("ascii", "replace")
        blobs[os.fsdecode(path_bytes)] = obj
    return blobs


def newline_lines(data):
    """Split on LF only, keeping line endings so newline changes count."""
    if not data:
        return []
    parts = data.split(b"\n")
    lines = [part + b"\n" for part in parts[:-1]]
    if parts[-1]:
        lines.append(parts[-1])
    return lines


def worktree_file_path(root, rel):
    if not rel or "\0" in rel or os.path.isabs(rel) or rel.startswith("/"):
        return None
    parts = rel.split("/")
    if any(part in ("", ".", "..") for part in parts):
        return None
    current = root
    for part in parts[:-1]:
        current = os.path.join(current, part)
        try:
            st = os.lstat(current)
        except OSError:
            return None
        if not stat.S_ISDIR(st.st_mode):
            return None
    return os.path.join(current, parts[-1])


def scan_worktree_file(root, rel):
    """Return (line_count, binary, content_hash) for a worktree path."""
    full = worktree_file_path(root, rel)
    if full is None:
        return 0, False, None
    try:
        st = os.lstat(full)
    except OSError:
        return 0, False, None
    if stat.S_ISLNK(st.st_mode):
        try:
            target = os.readlink(full)
        except OSError:
            return 0, False, None
        data = os.fsencode(target)
        return len(newline_lines(data)), False, "sha256:" + hashlib.sha256(data).hexdigest()
    if not stat.S_ISREG(st.st_mode):
        return 0, False, None
    digest = hashlib.sha256()
    lines = 0
    binary = False
    size = 0
    last = b""
    try:
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        fd = os.open(full, flags)
        with os.fdopen(fd, "rb") as handle:
            while True:
                chunk = handle.read(1024 * 1024)
                if not chunk:
                    break
                if size == 0 and b"\0" in chunk[:8192]:
                    binary = True
                size += len(chunk)
                digest.update(chunk)
                if not binary:
                    lines += chunk.count(b"\n")
                    last = chunk[-1:]
    except OSError:
        return 0, False, None
    if not binary and size and last != b"\n":
        lines += 1
    if binary:
        lines = 0
    return lines, binary, "sha256:" + digest.hexdigest()


def diff_blob_to_worktree(root, blob, path):
    """Return None when identical, else (added, deleted) from git diff."""
    raw = run_git(
        root,
        [
            "--no-pager",
            "diff",
            "--no-ext-diff",
            "--no-textconv",
            "--no-color",
            "--numstat",
            "-z",
            blob,
            "--",
            path,
        ],
    )
    if not raw:
        return None
    token = raw.split(b"\0", 1)[0]
    parts = token.split(b"\t", 2)
    if len(parts) != 3:
        raise GitError("could not parse worktree numstat entry")
    return parse_count(parts[0]), parse_count(parts[1])


def list_untracked(repo):
    raw = run_git(repo, ["ls-files", "--others", "--exclude-standard", "-z"])
    return [os.fsdecode(tok) for tok in raw.split(b"\0") if tok]


def generated_reason(path):
    clean = path.replace("\\", "/")
    lower = clean.lower()
    parts = [seg for seg in lower.split("/") if seg]
    if not parts:
        return None
    base = parts[-1]
    dirs = parts[:-1]
    if base in LOCK_BASENAMES or base.endswith(".lock") or base.endswith(".lockb"):
        return "lockfile"
    if base.endswith((".min.js", ".min.css", ".map")) or ".min." in base:
        return "minified or source map"
    if any(part in GENERATED_DIRS for part in dirs):
        return "generated or vendored directory"
    if base.endswith(".snap") or "__snapshots__" in dirs:
        return "test snapshot"
    if base.endswith(GENERATED_SUFFIXES) or ".generated." in base:
        return "generated code"
    return None


def short_hash(value):
    if ":" in value:
        return value.split(":", 1)[1][:12]
    return value[:12]


def plural(count, singular, plural_form=None):
    word = singular if count == 1 else (plural_form or singular + "s")
    return "%d %s" % (count, word)


def escape_display(value, limit=300):
    if value is None:
        return ""
    text = str(value)
    suffix = ""
    if limit and len(text) > limit:
        suffix = "...(+%d chars)" % (len(text) - limit)
        text = text[:limit]
    out = []
    for ch in text:
        code = ord(ch)
        if 0xDC80 <= code <= 0xDCFF:
            out.append("\\x%02x" % (code - 0xDC00))
        elif ch == "\\":
            out.append("\\\\")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif code < 0x20 or code == 0x7F or 0x80 <= code <= 0x9F:
            out.append("\\x%02x" % code)
        elif code > 0xFFFF:
            out.append("\\U%08x" % code)
        elif code in (0x200E, 0x200F, 0x202A, 0x202B, 0x202C, 0x202D, 0x202E,
                      0x2066, 0x2067, 0x2068, 0x2069):
            out.append("\\u%04x" % code)
        else:
            out.append(ch)
    return "".join(out) + suffix


def analyse(repo, base=None, head=None, include_generated=False,
            max_lines=1000, sitting_lines=400, max_files=50, top=10):
    top = max(0, top)
    validate_ref("--base", base)
    validate_ref("--head", head)
    root = git_toplevel(repo)
    head_sha = git_head_sha(root, "HEAD")
    if base is None:
        diff_args = ["HEAD", "--"]
        range_label = "working tree vs HEAD (" + head_sha[:12] + ")"
        committed = False
    else:
        head_ref = head or "HEAD"
        base_sha = git_head_sha(root, base)
        head_sha = git_head_sha(root, head_ref)
        diff_args = [base_sha + "..." + head_sha, "--"]
        range_label = (
            base + "..." + head_ref + " (base " + base_sha[:12]
            + ", head " + head_sha[:12] + ")"
        )
        committed = True

    changes = parse_name_status(root, diff_args)
    counts = parse_numstat(root, diff_args)
    if len(changes) != len(counts):
        raise GitError(
            "name-status and numstat disagree on entry count "
            "(%d vs %d)" % (len(changes), len(counts))
        )

    blobs = ls_tree_blobs(root, head_sha, [c["path"] for c in changes])
    records = []
    for change, (added, deleted) in zip(changes, counts):
        binary = added is None or deleted is None
        line_count = 0 if binary else (added + deleted)
        content_hash = None
        if change["status"] != "D":
            if committed:
                content_hash = blobs.get(change["path"])
            else:
                _, worktree_binary, content_hash = scan_worktree_file(
                    root, change["path"]
                )
                if worktree_binary:
                    binary = True
                    line_count = 0
        reason = generated_reason(change["path"])
        records.append(
            {
                "path": change["path"],
                "old_path": change["old_path"],
                "status": change["status"],
                "added": added,
                "deleted": deleted,
                "lines": line_count,
                "binary": binary,
                "hash": content_hash,
                "generated_reason": reason,
            }
        )

    if not committed:
        for path in list_untracked(root):
            existing = next((r for r in records if r["path"] == path), None)
            if existing is not None:
                if existing["status"] == "D":
                    old_obj = blobs.get(path)
                    if old_obj:
                        try:
                            diffed = diff_blob_to_worktree(root, old_obj, path)
                        except GitError:
                            diffed = False
                        if diffed is None:
                            records.remove(existing)
                        elif diffed is not False:
                            added, deleted = diffed
                            binary = added is None or deleted is None
                            _, _, content_hash = scan_worktree_file(root, path)
                            existing.update(
                                {
                                    "status": "M",
                                    "old_path": None,
                                    "added": added,
                                    "deleted": deleted,
                                    "lines": 0 if binary else added + deleted,
                                    "binary": binary,
                                    "hash": content_hash,
                                }
                            )
                continue
            lines, binary, content_hash = scan_worktree_file(root, path)
            records.append(
                {
                    "path": path,
                    "old_path": None,
                    "status": "A",
                    "added": None if binary else lines,
                    "deleted": None if binary else 0,
                    "lines": 0 if binary else lines,
                    "binary": binary,
                    "hash": content_hash,
                    "generated_reason": generated_reason(path),
                }
            )

    total_added = sum(r["added"] or 0 for r in records)
    total_deleted = sum(r["deleted"] or 0 for r in records)
    total_lines = sum(r["lines"] for r in records)
    binary_files = sum(1 for r in records if r["binary"])

    generated = [r for r in records if r["generated_reason"]]
    generated_lines = sum(
        r["lines"] for r in generated if not include_generated
    )

    groups = {}
    for record in records:
        if record["status"] == "D":
            continue
        if not include_generated and record["generated_reason"]:
            continue
        digest = record["hash"]
        if digest is None:
            continue
        groups.setdefault(digest, []).append(record)

    duplicates = []
    for digest in sorted(groups):
        members = groups[digest]
        if len(members) < 2:
            continue
        if sum(member["lines"] for member in members) == 0:
            continue
        saved = sum(member["lines"] for member in members) - max(
            member["lines"] for member in members
        )
        duplicates.append(
            {
                "hash": digest,
                "files": [
                    {
                        "path": member["path"],
                        "lines": member["lines"],
                        "generated_reason": member["generated_reason"],
                    }
                    for member in sorted(members, key=lambda m: m["path"])
                ],
                "lines_total": sum(member["lines"] for member in members),
                "lines_saved": saved,
            }
        )
    duplicates = [group for group in duplicates if group["lines_saved"] > 0]
    duplicates.sort(key=lambda group: (-group["lines_saved"], -group["lines_total"], group["hash"]))
    duplicate_savings = sum(group["lines_saved"] for group in duplicates)

    effective_lines = total_lines - generated_lines - duplicate_savings
    if effective_lines < 0:
        effective_lines = 0

    largest = sorted(
        records,
        key=lambda r: (-r["lines"], r["path"]),
    )[:top]

    warnings = []
    if duplicates:
        extra_copies = sum(len(g["files"]) - 1 for g in duplicates)
        warnings.append(
            "Duplicates: %s of %s; %d lines saved. Review the content once, "
            "but check each copy's path and role."
            % (
                plural(extra_copies, "duplicate copy", "duplicate copies"),
                plural(len(duplicates), "unique content", "unique contents"),
                duplicate_savings,
            )
        )
    ambiguous_generated = [
        r for r in generated if r["generated_reason"] == "generated or vendored directory"
    ]
    if ambiguous_generated and not include_generated:
        warnings.append(
            "%s under common generated/vendored directory names are excluded "
            "from effective size; verify they are generated or pass "
            "--include-generated."
            % plural(len(ambiguous_generated), "file")
        )
    if effective_lines > max_lines:
        warnings.append(
            "Effective diff is %d lines; a change this large should be split "
            "or rewritten smaller before review (threshold %d)."
            % (effective_lines, max_lines)
        )
    if len(records) > max_files:
        warnings.append(
            "%d files changed (threshold %d); spread across this many files is "
            "hard to review even when the line count looks small."
            % (len(records), max_files)
        )

    min_sittings = 0
    max_sittings = 0
    if effective_lines:
        min_sittings = (effective_lines + sitting_lines - 1) // sitting_lines
        half = max(1, sitting_lines // 2)
        max_sittings = (effective_lines + half - 1) // half

    result = {
        "range": range_label,
        "head": head_sha,
        "files_changed": len(records),
        "additions": total_added,
        "deletions": total_deleted,
        "total_lines": total_lines,
        "binary_files": binary_files,
        "effective_lines": effective_lines,
        "generated_excluded": not include_generated,
        "generated_lines_excluded": generated_lines,
        "duplicate_lines_saved": duplicate_savings,
        "duplicates": duplicates,
        "generated": [
            {
                "path": r["path"],
                "lines": r["lines"],
                "reason": r["generated_reason"],
            }
            for r in sorted(generated, key=lambda r: (-r["lines"], r["path"]))
        ],
        "largest": [
            {
                "path": r["path"],
                "status": r["status"],
                "added": r["added"],
                "deleted": r["deleted"],
                "lines": r["lines"],
                "binary": r["binary"],
                "generated_reason": r["generated_reason"],
            }
            for r in largest
        ],
        "sittings": {
            "min": min_sittings,
            "max": max_sittings,
            "sitting_lines": sitting_lines,
        },
        "warnings": warnings,
    }
    return result


def format_human(result, top=10):
    lines = []
    lines.append("Pre-flight: " + escape_display(result["range"]))
    lines.append("Head: " + escape_display(result["head"]))
    lines.append(
        "Files changed: %d (+%d, -%d, %d binary)"
        % (
            result["files_changed"],
            result["additions"],
            result["deletions"],
            result["binary_files"],
        )
    )
    if result["generated_excluded"]:
        lines.append(
            "Generated/lock/vendor excluded: %d files, %d lines"
            % (len(result["generated"]), result["generated_lines_excluded"])
        )
    else:
        lines.append(
            "Generated/lock/vendor: %d files (included in effective size)"
            % len(result["generated"])
        )
    duplicate_files = sum(len(group["files"]) for group in result["duplicates"])
    lines.append(
        "Duplicates: %s, %s, %d lines total (%d lines saved)"
        % (
            plural(len(result["duplicates"]), "group"),
            plural(duplicate_files, "file"),
            sum(g["lines_total"] for g in result["duplicates"]),
            result["duplicate_lines_saved"],
        )
    )
    lines.append("Effective review size: %d lines" % result["effective_lines"])
    sittings = result["sittings"]
    if result["effective_lines"]:
        if sittings["min"] == sittings["max"]:
            lines.append(
                "Review load: %s (up to %d lines per sitting)"
                % (plural(sittings["min"], "focused sitting"), sittings["sitting_lines"])
            )
        else:
            lines.append(
                "Review load: %d to %d sittings (at %d lines per sitting: %d; "
                "at %d lines per sitting: %d)"
                % (
                    sittings["min"],
                    sittings["max"],
                    sittings["sitting_lines"],
                    sittings["min"],
                    max(1, sittings["sitting_lines"] // 2),
                    sittings["max"],
                )
            )
    lines.append("")

    if result["warnings"]:
        lines.append("Warnings:")
        for warning in result["warnings"]:
            lines.append("  - " + warning)
    else:
        lines.append("Warnings: none")
    lines.append("")

    if result["duplicates"]:
        lines.append("Duplicates (review content once, check each path):")
        for group in result["duplicates"]:
            lines.append(
                "  - %s: %s, %d lines total, %d saved"
                % (
                    short_hash(group["hash"]),
                    plural(len(group["files"]), "file"),
                    group["lines_total"],
                    group["lines_saved"],
                )
            )
            shown = group["files"][:top]
            for member in shown:
                suffix = (
                    " [%s]" % escape_display(member["generated_reason"])
                    if member["generated_reason"]
                    else ""
                )
                lines.append(
                    "      %s (%d lines)%s"
                    % (escape_display(member["path"]), member["lines"], suffix)
                )
            if len(group["files"]) > top:
                lines.append("      ... and %d more" % (len(group["files"]) - top))
        lines.append("")

    lines.append("Largest files:")
    if not result["largest"]:
        lines.append("  (none)")
    for idx, entry in enumerate(result["largest"], 1):
        counts = "binary" if entry["binary"] else "+%d -%d" % (
            entry["added"] or 0,
            entry["deleted"] or 0,
        )
        suffix = (
            " [%s]" % escape_display(entry["generated_reason"])
            if entry["generated_reason"]
            else ""
        )
        lines.append(
            "  %d. %s  %s  (%d lines)%s"
            % (idx, escape_display(entry["path"]), counts, entry["lines"], suffix)
        )

    if result["generated"]:
        lines.append("")
        lines.append("Generated/lock/vendor files:")
        for entry in result["generated"]:
            lines.append(
                "  - %s (%d lines, %s)"
                % (
                    escape_display(entry["path"]),
                    entry["lines"],
                    escape_display(entry["reason"]),
                )
            )
    return "\n".join(lines)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(
        description=(
            "Size a diff for review: effective lines, generated files, "
            "byte-identical copies and split warnings."
        )
    )
    parser.add_argument("--repo", default=".", help="repository path (default: .)")
    parser.add_argument(
        "--base",
        help="base ref; compares base...head (merge-base diff). Default: working tree vs HEAD.",
    )
    parser.add_argument("--head", help="head ref for --base (default: HEAD)")
    parser.add_argument(
        "--include-generated",
        action="store_true",
        help="count generated/lock/vendor files in the effective size",
    )
    parser.add_argument(
        "--max-lines",
        type=int,
        default=1000,
        help="effective line threshold for the split warning (default: 1000)",
    )
    parser.add_argument(
        "--sitting-lines",
        type=int,
        default=400,
        help="lines per focused review sitting (default: 400)",
    )
    parser.add_argument(
        "--max-files",
        type=int,
        default=50,
        help="changed-file threshold for the split warning (default: 50)",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=10,
        help="number of largest files to show (default: 10)",
    )
    parser.add_argument("--json", action="store_true", help="emit JSON")
    parser.add_argument(
        "--fail-on-warn",
        action="store_true",
        help="exit 1 when the pre-flight has warnings",
    )
    args = parser.parse_args(argv)

    if args.head and not args.base:
        parser.error("--head requires --base")
    if args.sitting_lines <= 0:
        parser.error("--sitting-lines must be positive")
    if args.max_lines < 0 or args.max_files < 0 or args.top < 0:
        parser.error("thresholds and --top cannot be negative")

    try:
        result = analyse(
            args.repo,
            base=args.base,
            head=args.head,
            include_generated=args.include_generated,
            max_lines=args.max_lines,
            sitting_lines=args.sitting_lines,
            max_files=args.max_files,
            top=args.top,
        )
    except GitError as exc:
        sys.stderr.write("review_preflight: " + escape_display(str(exc)) + "\n")
        return 2

    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(format_human(result, top=args.top))
    if args.fail_on_warn and result["warnings"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
