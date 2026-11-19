#!/usr/bin/env python3
"""Capture a review diff and its source versions without changing the worktree."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit


class CaptureError(Exception):
    pass


def run(args, *, cwd=None, allowed=(0,)):
    result = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode not in allowed:
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise CaptureError(f"{' '.join(args)} failed ({result.returncode}): {detail}")
    return result.stdout


def git(root, *args, allowed=(0,)):
    return run(["git", "-C", str(root), *args], allowed=allowed)


def text(data):
    return data.decode("utf-8", "surrogateescape").strip()


def oid(value, label):
    if not re.fullmatch(r"[0-9a-f]{40,64}", value):
        raise CaptureError(f"Invalid {label} commit ID: {value!r}")
    return value


def repository(value):
    parts = value.split("/")
    if len(parts) == 2:
        host, owner, name = "github.com", *parts
    elif len(parts) == 3:
        host, owner, name = parts
    else:
        raise CaptureError("--repo must be OWNER/REPO or HOST/OWNER/REPO")
    if not re.fullmatch(r"[A-Za-z0-9.-]+", host) or any(
        not re.fullmatch(r"[A-Za-z0-9_.-]+", part) or part in {".", ".."}
        for part in (owner, name)
    ):
        raise CaptureError(f"Invalid repository: {value!r}")
    return host, owner, name


def pr_metadata(repo, number):
    fields = "number,url,title,body,baseRefName,headRefName,baseRefOid,headRefOid"
    raw = run(["gh", "pr", "view", str(number), "--repo", repo, "--json", fields])
    try:
        data = json.loads(raw)
        if data["number"] != number:
            raise CaptureError("GitHub returned a different pull request number")
        host, owner, name = repository(repo)
        url = urlsplit(data["url"])
        if (
            url.scheme != "https"
            or (url.hostname or "").lower() != host.lower()
            or url.path.rstrip("/").lower() != f"/{owner}/{name}/pull/{number}".lower()
        ):
            raise CaptureError(f"GitHub returned a pull request from a different repository: {data['url']}")
        for name in ("baseRefOid", "headRefOid"):
            oid(data[name], name)
        return data
    except (ValueError, KeyError, TypeError) as exc:
        raise CaptureError(f"Invalid pull request metadata: {exc}") from exc


def github_merge_base(repo, base, head):
    host, owner, name = repository(repo)
    endpoint = f"repos/{owner}/{name}/compare/{base}...{head}"
    result = run(["gh", "api", "--hostname", host, endpoint, "--jq", ".merge_base_commit.sha"])
    return oid(text(result), "GitHub merge base")


def require_commit(root, commit):
    try:
        actual = text(git(root, "rev-parse", "--verify", f"{commit}^{{commit}}"))
    except CaptureError as exc:
        raise CaptureError(
            f"Commit {commit} is not available locally. Fetch that exact commit from the "
            "correct repository and retry; no branch or remote-tracking ref was changed."
        ) from exc
    if actual != commit:
        raise CaptureError(f"Expected commit {commit}, but Git resolved {actual}")


def merge_base(root, base, head):
    result = text(git(root, "merge-base", "--all", base, head)).splitlines()
    if len(result) != 1:
        raise CaptureError("Expected exactly one merge base; refusing an ambiguous comparison")
    return oid(result[0], "local merge base")


def diff(root, base, head=None):
    args = ["diff", "--binary", "--full-index", "--no-ext-diff", "--no-textconv", "--no-renames", base]
    if head is not None:
        args.append(head)
    return git(root, *args, "--")


def changed_paths(root, base, head=None):
    args = ["diff", "--name-only", "-z", "--no-ext-diff", "--no-textconv", "--no-renames", base]
    if head is not None:
        args.append(head)
    return paths(git(root, *args, "--"))


def numstat(root, base, head=None):
    args = ["diff", "--numstat", "-z", "--no-ext-diff", "--no-textconv", "--no-renames", base]
    if head is not None:
        args.append(head)
    return count_numstat(git(root, *args, "--"))


def count_numstat(data):
    additions = deletions = 0
    entries = iter(data.split(b"\0"))
    for entry in entries:
        if not entry:
            continue
        fields = entry.split(b"\t", 2)
        if len(fields) != 3:
            raise CaptureError("Could not parse Git numstat output")
        if not fields[2]:
            try:
                old_path, new_path = next(entries), next(entries)
            except StopIteration as exc:
                raise CaptureError("Incomplete Git numstat path pair") from exc
            if not old_path or not new_path:
                raise CaptureError("Invalid Git numstat path pair")
        for value, name in ((fields[0], "additions"), (fields[1], "deletions")):
            if value != b"-" and not value.isdigit():
                raise CaptureError(f"Invalid {name} in Git numstat output")
        additions += 0 if fields[0] == b"-" else int(fields[0])
        deletions += 0 if fields[1] == b"-" else int(fields[1])
    return additions, deletions


def paths(data):
    return [os.fsdecode(item) for item in data.split(b"\0") if item]


def validate_path(path):
    parts = path.split("/")
    if not path or path.startswith("/") or any(part in {"", ".", "..", ".git"} for part in parts):
        raise CaptureError(f"Unsafe repository path: {path!r}")


def worktree_file(root, path):
    validate_path(path)
    location = root / path
    try:
        info = location.lstat()
    except FileNotFoundError:
        return {"kind": "deleted"}, None
    if stat.S_ISLNK(info.st_mode):
        data = os.fsencode(os.readlink(location))
        kind = "symlink"
    elif stat.S_ISREG(info.st_mode):
        data = location.read_bytes()
        kind = "file"
    else:
        raise CaptureError(f"Cannot freeze non-file path {path!r}; submodules and special files require separate review")
    return {
        "kind": kind,
        "sha256": hashlib.sha256(data).hexdigest(),
        "size": len(data),
        "executable": bool(info.st_mode & stat.S_IXUSR) if kind == "file" else False,
    }, data


def untracked_diff(root, path):
    prefix = ["git", "-C", str(root), "diff", "--no-index", "--no-ext-diff", "--no-textconv", "--no-renames"]
    patch = run(prefix + ["--binary", "--full-index", "--", "/dev/null", path], allowed=(0, 1))
    stats = run(prefix + ["--numstat", "-z", "--", "/dev/null", path], allowed=(0, 1))
    return patch, count_numstat(stats)


def remote_base(root, remote, branch):
    if not remote or not branch or branch.startswith("-"):
        raise CaptureError("A remote and its default branch are required for a non-PR branch review")
    ref = f"refs/heads/{branch}"
    output = text(git(root, "ls-remote", "--heads", remote, ref)).splitlines()
    if len(output) != 1:
        raise CaptureError(f"Could not uniquely resolve {remote} {ref}")
    fields = output[0].split("\t")
    if len(fields) != 2 or fields[1] != ref:
        raise CaptureError(f"Unexpected remote ref response for {ref}")
    return oid(fields[0], "remote base")


def verify_pr_unchanged(repo, number, before):
    after = pr_metadata(repo, number)
    if any(before[field] != after[field] for field in ("baseRefOid", "headRefOid")):
        raise CaptureError("The PR base or head changed during capture; retry with a fresh snapshot")


def require_output_outside_worktree(output):
    parent = output.parent
    while not parent.exists():
        parent = parent.parent
    result = subprocess.run(
        ["git", "-C", str(parent), "rev-parse", "--show-toplevel"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    if result.returncode == 0:
        raise CaptureError(f"The snapshot output must be outside any Git worktree: {output}")
    detail = result.stderr.decode("utf-8", "replace").strip()
    if "not a git repository" not in detail.lower():
        raise CaptureError(f"Could not verify the snapshot output directory: {detail}")


def capture(args):
    root = Path(text(git(Path.cwd(), "rev-parse", "--show-toplevel"))).resolve()
    output = Path(args.output).expanduser().resolve()
    if output == root or root in output.parents:
        raise CaptureError("The snapshot output must be outside the repository worktree")
    if output.exists():
        raise CaptureError(f"Output already exists; choose a new directory: {output}")
    require_output_outside_worktree(output)
    if bool(args.repo) != bool(args.pr):
        raise CaptureError("--repo and --pr must be provided together")
    if args.pr is not None and args.pr <= 0:
        raise CaptureError("--pr must be a positive pull request number")
    if args.scope == "pr" and not args.pr:
        raise CaptureError("PR scope requires --repo and --pr")
    if args.repo:
        repository(args.repo)

    before = pr_metadata(args.repo, args.pr) if args.pr else None
    local_head = oid(text(git(root, "rev-parse", "--verify", "HEAD^{commit}")), "local HEAD")
    if args.scope == "branch-local" and text(git(root, "rev-parse", "--is-shallow-repository")) == "true":
        raise CaptureError("Cannot verify a local branch merge base in a shallow repository; fetch full history and retry")
    if before and args.scope == "uncommitted":
        require_commit(root, before["baseRefOid"])
        merge_base(root, before["baseRefOid"], local_head)
    source_head = before["headRefOid"] if args.scope == "pr" else local_head
    require_commit(root, source_head)
    status_before = git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all")
    base = None
    common = None
    if args.scope in {"pr", "branch-local"}:
        if before:
            base = before["baseRefOid"]
        else:
            base = remote_base(root, args.base_remote, args.base_branch)
        require_commit(root, base)
        common = merge_base(root, base, source_head)
        if before and args.scope == "pr":
            remote_common = github_merge_base(args.repo, base, source_head)
            if common != remote_common:
                raise CaptureError(
                    f"Local merge base {common} differs from GitHub merge base {remote_common}; "
                    "check shallow history or repository identity"
                )
        if before and args.scope == "branch-local" and local_head != before["headRefOid"] and not args.allow_head_mismatch:
            raise CaptureError(
                f"Local HEAD {local_head} differs from PR head {before['headRefOid']}; "
                "choose a scope explicitly before passing --allow-head-mismatch"
            )
        diff_base = common
    else:
        diff_base = local_head

    local_scope = args.scope != "pr"
    worktree_diff_before = diff(root, local_head) if local_scope else None
    patch = diff(root, diff_base, None if local_scope else source_head)
    changed = changed_paths(root, diff_base, None if local_scope else source_head)
    additions, deletions = numstat(root, diff_base, None if local_scope else source_head)
    local_paths = changed_paths(root, local_head) if local_scope else []
    untracked = paths(git(root, "ls-files", "--others", "--exclude-standard", "-z")) if local_scope else []

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".review-capture-", dir=output.parent) as temp:
        stage = Path(temp) / "snapshot"
        stage.mkdir()
        blobs = stage / "overlay"
        blobs.mkdir()
        overlay = {}
        untracked_set = set(untracked)
        for path in sorted(set(local_paths + untracked)):
            entry, data = worktree_file(root, path)
            if path in untracked_set and entry["kind"] == "deleted":
                raise CaptureError(f"Untracked file disappeared during capture: {path!r}")
            if data is not None:
                blob_name = hashlib.sha256(os.fsencode(path)).hexdigest()
                (blobs / blob_name).write_bytes(data)
                entry["blob"] = f"overlay/{blob_name}"
            overlay[path] = entry
            if path in untracked_set:
                extra, (added, removed) = untracked_diff(root, path)
                patch += extra
                additions += added
                deletions += removed
        changed = sorted(set(changed + untracked))

        if local_scope:
            if status_before != git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all"):
                raise CaptureError("The worktree changed during capture; retry")
            if worktree_diff_before != diff(root, local_head):
                raise CaptureError("Tracked worktree changes changed during capture; retry")
            if local_head != text(git(root, "rev-parse", "--verify", "HEAD^{commit}")):
                raise CaptureError("Local HEAD changed during capture; retry")
            for path, entry in overlay.items():
                current, _ = worktree_file(root, path)
                if current != {key: value for key, value in entry.items() if key != "blob"}:
                    raise CaptureError(f"Worktree path changed during capture: {path!r}")
        if before:
            verify_pr_unchanged(args.repo, args.pr, before)
        elif args.scope == "branch-local" and base != remote_base(root, args.base_remote, args.base_branch):
            raise CaptureError("The remote base changed during capture; retry")

        manifest = {
            "scope": args.scope,
            "repository": args.repo,
            "repository_root": str(root),
            "pull_request": before,
            "base_commit": base,
            "merge_base": common,
            "source_head": source_head,
            "local_head": local_head,
            "local_head_matches_pr": local_head == before["headRefOid"] if before else None,
            "local_changes_excluded": bool(status_before) if args.scope == "pr" else False,
            "diff_command": ["git", "diff", "--binary", "--full-index", "--no-ext-diff", "--no-textconv", "--no-renames", diff_base] + ([] if local_scope else [source_head]) + ["--"],
            "untracked_diff_command": "git diff --no-index --binary --full-index --no-ext-diff --no-textconv --no-renames -- /dev/null <path>" if local_scope else None,
            "changed_files": changed,
            "files_changed": len(changed),
            "insertions": additions,
            "deletions": deletions,
            "lines_changed": additions + deletions,
            "diff_sha256": hashlib.sha256(patch).hexdigest(),
            "untracked_files": untracked,
            "overlay": overlay,
        }
        (stage / "review.diff").write_bytes(patch)
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=True) + "\n")
        os.rename(stage, output)
    print(json.dumps(manifest, indent=2, ensure_ascii=True))


def read_source(args):
    snapshot = Path(args.snapshot).expanduser().resolve()
    manifest = json.loads((snapshot / "manifest.json").read_text())
    path = args.path
    validate_path(path)
    overlay = manifest["overlay"].get(path)
    if overlay:
        if overlay["kind"] == "deleted":
            raise CaptureError(f"Path was deleted in the captured local changes: {path}")
        if overlay["kind"] == "symlink":
            raise CaptureError(f"Path is a symlink in the captured snapshot; do not follow it: {path}")
        blob = (snapshot / overlay["blob"]).read_bytes()
        if hashlib.sha256(blob).hexdigest() != overlay["sha256"]:
            raise CaptureError(f"Captured source content changed: {path}")
        sys.stdout.buffer.write(blob)
        return
    root = Path(manifest["repository_root"])
    head = oid(manifest["source_head"], "captured source head")
    mode = git(root, "ls-tree", "-z", head, "--", f":(literal){path}")
    if not mode:
        raise CaptureError(f"Path is not present at captured head {head}: {path}")
    entry = mode.split(b"\0", 1)[0].split(b"\t", 1)[0].split()
    if len(entry) != 3 or entry[0] not in {b"100644", b"100755"} or entry[1] != b"blob":
        raise CaptureError(f"Path is not a regular Git blob at the captured head: {path}")
    sys.stdout.buffer.write(git(root, "show", f"{head}:{path}"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    take = commands.add_parser("capture", help="capture a PR or local review snapshot")
    take.add_argument("--scope", required=True, choices=("pr", "branch-local", "uncommitted"))
    take.add_argument("--repo", help="base repository OWNER/REPO or HOST/OWNER/REPO")
    take.add_argument("--pr", type=int, help="associated PR number")
    take.add_argument("--output", required=True, help="new directory outside the worktree")
    take.add_argument("--base-remote", help="remote for a branch review without a PR")
    take.add_argument("--base-branch", help="remote branch for a branch review without a PR")
    take.add_argument("--allow-head-mismatch", action="store_true", help="confirm intentional local branch review when local and PR heads differ")
    read = commands.add_parser("read-source", help="read a file from a captured snapshot")
    read.add_argument("--snapshot", required=True)
    read.add_argument("--path", required=True, help="repository-relative path")
    args = parser.parse_args()
    try:
        if args.command == "capture":
            capture(args)
        else:
            read_source(args)
    except (CaptureError, OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
