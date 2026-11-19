import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "capture-review.py"


class CaptureReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.env = os.environ.copy()
        self.env.update({
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.com",
        })
        self.git("init", "-q", "-b", "main")
        (self.repo / "feature.txt").write_text("before\n")
        self.git("add", "feature.txt")
        self.git("commit", "-qm", "base")
        self.old_base = self.git("rev-parse", "HEAD").strip()
        self.git("switch", "-qc", "feature")
        (self.repo / "feature.txt").write_text("feature\n")
        self.git("commit", "-qam", "feature")
        self.git("switch", "-q", "main")
        (self.repo / "upstream.txt").write_text("unrelated upstream\n")
        self.git("add", "upstream.txt")
        self.git("commit", "-qm", "upstream")
        self.base = self.git("rev-parse", "HEAD").strip()
        self.git("switch", "-q", "feature")
        self.git("merge", "-q", "--no-edit", "main")
        self.head = self.git("rev-parse", "HEAD").strip()
        self.git("update-ref", "refs/remotes/origin/main", self.old_base)

        self.metadata = {
            "number": 123,
            "url": "https://github.com/base/repo/pull/123",
            "title": "test",
            "body": "intent",
            "baseRefName": "main",
            "headRefName": "feature",
            "baseRefOid": self.base,
            "headRefOid": self.head,
        }
        self.metadata_path = self.root / "metadata.json"
        self.metadata_path.write_text(json.dumps(self.metadata))
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        gh = bin_dir / "gh"
        gh.write_text(
            "#!" + sys.executable + "\n"
            "import json, os, sys\n"
            "from pathlib import Path\n"
            "if os.environ.get('FAKE_GH_FAIL'):\n"
            "    print('GitHub unavailable', file=sys.stderr); sys.exit(1)\n"
            "m = json.loads(Path(os.environ['FAKE_GH_METADATA']).read_text())\n"
            "if sys.argv[1:3] == ['pr', 'view']:\n"
            "    p = Path(os.environ['FAKE_GH_COUNTER'])\n"
            "    n = int(p.read_text()) + 1 if p.exists() else 1\n"
            "    p.write_text(str(n))\n"
            "    if n > 1 and os.environ.get('FAKE_GH_MOVED'):\n"
            "        m['headRefOid'] = os.environ['FAKE_GH_MOVED']\n"
            "    if n > 1 and os.environ.get('FAKE_GH_MOVED_BASE'):\n"
            "        m['baseRefOid'] = os.environ['FAKE_GH_MOVED_BASE']\n"
            "    print(json.dumps(m))\n"
            "elif sys.argv[1] == 'api':\n"
            "    print(os.environ.get('FAKE_GH_MERGE_BASE', m['baseRefOid']))\n"
            "else:\n"
            "    sys.exit(2)\n"
        )
        gh.chmod(0o755)
        self.env["PATH"] = str(bin_dir) + os.pathsep + self.env["PATH"]
        self.env["FAKE_GH_METADATA"] = str(self.metadata_path)
        self.env["FAKE_GH_COUNTER"] = str(self.root / "counter")

    def git(self, *args):
        result = subprocess.run(
            ["git", "-C", str(self.repo), *args],
            env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
        )
        return result.stdout.decode()

    def command(self, *args, success=True):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=self.repo, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        if success:
            self.assertEqual(result.returncode, 0, result.stderr.decode())
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout.decode())
        return result

    def snapshot(self, scope="pr", *extra):
        out = self.root / f"snapshot-{scope}"
        result = self.command(
            "capture", "--scope", scope, "--repo", "base/repo", "--pr", "123",
            "--output", str(out), *extra,
        )
        return out, json.loads(result.stdout)

    def source(self, snapshot, path, success=True):
        return self.command(
            "read-source", "--snapshot", str(snapshot), "--path", path, success=success,
        )

    def test_pr_uses_verified_base_not_stale_remote_tracking_ref(self):
        out, manifest = self.snapshot()
        self.assertEqual(manifest["base_commit"], self.base)
        self.assertEqual(manifest["merge_base"], self.base)
        self.assertEqual(manifest["source_head"], self.head)
        self.assertEqual(manifest["changed_files"], ["feature.txt"])
        self.assertNotIn(b"upstream.txt", (out / "review.diff").read_bytes())
        self.assertEqual(manifest["files_changed"], 1)
        self.assertEqual(manifest["lines_changed"], 2)

    def test_pr_source_stays_pinned_when_worktree_changes_after_capture(self):
        out, _ = self.snapshot()
        (self.repo / "feature.txt").write_text("new worktree contents\n")
        self.assertEqual(self.source(out, "feature.txt").stdout, b"feature\n")

    def test_pr_can_review_remote_head_when_local_head_is_behind(self):
        self.git("switch", "-q", "--detach", self.old_base)
        out, manifest = self.snapshot()
        self.assertFalse(manifest["local_head_matches_pr"])
        self.assertEqual(self.source(out, "feature.txt").stdout, b"feature\n")

    def test_moving_pr_during_capture_fails_without_publishing_snapshot(self):
        self.env["FAKE_GH_MOVED"] = self.old_base
        out = self.root / "moving"
        result = self.command(
            "capture", "--scope", "pr", "--repo", "base/repo", "--pr", "123",
            "--output", str(out), success=False,
        )
        self.assertIn(b"changed during capture", result.stderr)
        self.assertFalse(out.exists())

    def test_moving_base_during_capture_fails_without_publishing_snapshot(self):
        self.env["FAKE_GH_MOVED_BASE"] = self.old_base
        out = self.root / "moving-base"
        result = self.command(
            "capture", "--scope", "pr", "--repo", "base/repo", "--pr", "123",
            "--output", str(out), success=False,
        )
        self.assertIn(b"changed during capture", result.stderr)
        self.assertFalse(out.exists())

    def test_wrong_repository_is_rejected(self):
        self.metadata["url"] = "https://github.com/other/repo/pull/123"
        self.metadata_path.write_text(json.dumps(self.metadata))
        result = self.command(
            "capture", "--scope", "pr", "--repo", "base/repo", "--pr", "123",
            "--output", str(self.root / "wrong-repo"), success=False,
        )
        self.assertIn(b"different repository", result.stderr)

    def test_github_failure_does_not_fall_back_to_local_refs(self):
        self.env["FAKE_GH_FAIL"] = "1"
        out = self.root / "unavailable"
        result = self.command(
            "capture", "--scope", "pr", "--repo", "base/repo", "--pr", "123",
            "--output", str(out), success=False,
        )
        self.assertIn(b"GitHub unavailable", result.stderr)
        self.assertFalse(out.exists())

    def test_github_merge_base_mismatch_fails(self):
        self.env["FAKE_GH_MERGE_BASE"] = self.old_base
        result = self.command(
            "capture", "--scope", "pr", "--repo", "base/repo", "--pr", "123",
            "--output", str(self.root / "mismatch"), success=False,
        )
        self.assertIn(b"differs from GitHub merge base", result.stderr)

    def test_local_scope_freezes_staged_unstaged_untracked_and_binary(self):
        (self.repo / "feature.txt").write_text("staged\n")
        self.git("add", "feature.txt")
        index_before = self.git("diff", "--cached", "--binary")
        (self.repo / "feature.txt").write_text("staged and unstaged\n")
        (self.repo / "new.bin").write_bytes(b"\0binary")
        (self.repo / "empty.txt").write_bytes(b"")
        (self.repo / "untracked.txt").write_text("untracked\n")
        out, manifest = self.snapshot("branch-local")
        self.assertEqual(
            manifest["changed_files"],
            ["empty.txt", "feature.txt", "new.bin", "untracked.txt"],
        )
        self.assertEqual(manifest["overlay"]["new.bin"]["size"], 7)
        self.assertIn(b"GIT binary patch", (out / "review.diff").read_bytes())
        self.assertEqual(self.git("diff", "--cached", "--binary"), index_before)
        (self.repo / "feature.txt").write_text("changed later\n")
        (self.repo / "untracked.txt").unlink()
        self.assertEqual(self.source(out, "feature.txt").stdout, b"staged and unstaged\n")
        self.assertEqual(self.source(out, "untracked.txt").stdout, b"untracked\n")
        self.assertEqual(self.source(out, "new.bin").stdout, b"\0binary")
        self.assertEqual(self.source(out, "empty.txt").stdout, b"")
        self.assertEqual(self.source(out, "upstream.txt").stdout, b"unrelated upstream\n")

    def test_uncommitted_scope_preserves_deletions_and_symlinks(self):
        (self.repo / "feature.txt").unlink()
        (self.repo / "link").symlink_to("upstream.txt")
        out, manifest = self.snapshot("uncommitted")
        self.assertEqual(manifest["overlay"]["feature.txt"]["kind"], "deleted")
        self.assertEqual(manifest["overlay"]["link"]["kind"], "symlink")
        self.assertIn(b"deleted", self.source(out, "feature.txt", success=False).stderr)
        self.assertIn(b"symlink", self.source(out, "link", success=False).stderr)

    def test_source_reader_detects_modified_overlay_blob(self):
        (self.repo / "feature.txt").write_text("captured\n")
        out, manifest = self.snapshot("uncommitted")
        (out / manifest["overlay"]["feature.txt"]["blob"]).write_text("tampered\n")
        self.assertIn(b"content changed", self.source(out, "feature.txt", success=False).stderr)

    def test_untracked_filename_with_newline_is_preserved(self):
        name = "untracked\nname.txt"
        (self.repo / name).write_text("content\n")
        out, manifest = self.snapshot("uncommitted")
        self.assertIn(name, manifest["changed_files"])
        self.assertEqual(self.source(out, name).stdout, b"content\n")

    def test_local_branch_head_mismatch_requires_confirmation(self):
        self.git("switch", "-q", "--detach", self.old_base)
        out = self.root / "local-mismatch"
        result = self.command(
            "capture", "--scope", "branch-local", "--repo", "base/repo", "--pr", "123",
            "--output", str(out), success=False,
        )
        self.assertIn(b"differs from PR head", result.stderr)
        self.assertFalse(out.exists())
        out, manifest = self.snapshot("branch-local", "--allow-head-mismatch")
        self.assertFalse(manifest["local_head_matches_pr"])
        self.assertEqual(manifest["source_head"], self.old_base)

    def test_missing_pr_head_fails_instead_of_using_local_head(self):
        self.metadata["headRefOid"] = "f" * 40
        self.metadata_path.write_text(json.dumps(self.metadata))
        result = self.command(
            "capture", "--scope", "pr", "--repo", "base/repo", "--pr", "123",
            "--output", str(self.root / "missing"), success=False,
        )
        self.assertIn(b"is not available locally", result.stderr)

    def test_output_must_be_new_and_outside_worktree(self):
        result = self.command(
            "capture", "--scope", "uncommitted", "--output", str(self.repo / "snapshot"),
            success=False,
        )
        self.assertIn(b"outside the repository worktree", result.stderr)
        existing = self.root / "existing"
        existing.mkdir()
        result = self.command(
            "capture", "--scope", "uncommitted", "--output", str(existing), success=False,
        )
        self.assertIn(b"Output already exists", result.stderr)

    def test_output_inside_another_worktree_is_rejected(self):
        other = self.root / "other"
        other.mkdir()
        subprocess.run(["git", "init", "-q", str(other)], env=self.env, check=True)
        result = self.command(
            "capture", "--scope", "uncommitted", "--output", str(other / "snapshot"),
            success=False,
        )
        self.assertIn(b"outside any Git worktree", result.stderr)

    def test_non_pr_branch_uses_live_remote_base_not_tracking_ref(self):
        self.git("remote", "add", "origin", str(self.repo))
        out = self.root / "non-pr"
        result = self.command(
            "capture", "--scope", "branch-local", "--base-remote", "origin",
            "--base-branch", "main", "--output", str(out),
        )
        manifest = json.loads(result.stdout)
        self.assertEqual(manifest["base_commit"], self.base)
        self.assertEqual(manifest["changed_files"], ["feature.txt"])

    def test_local_branch_in_shallow_clone_fails_instead_of_guessing_merge_base(self):
        shallow = self.root / "shallow"
        result = subprocess.run(
            ["git", "clone", "-q", "--depth", "1", "--branch", "feature", self.repo.as_uri(), str(shallow)],
            env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.repo = shallow
        result = self.command(
            "capture", "--scope", "branch-local", "--base-remote", "origin",
            "--base-branch", "main", "--output", str(self.root / "shallow-snapshot"),
            success=False,
        )
        self.assertIn(b"shallow repository", result.stderr)

    def test_rename_is_captured_as_deleted_and_added_without_modifying_index(self):
        self.git("mv", "feature.txt", "renamed.txt")
        index_before = self.git("diff", "--cached", "--binary")
        out, manifest = self.snapshot("uncommitted")
        self.assertEqual(manifest["changed_files"], ["feature.txt", "renamed.txt"])
        self.assertEqual(manifest["overlay"]["feature.txt"]["kind"], "deleted")
        self.assertEqual(self.source(out, "renamed.txt").stdout, b"feature\n")
        self.assertEqual(self.git("diff", "--cached", "--binary"), index_before)

    def test_staged_comment_explicitly_targets_base_repository(self):
        stage_script = SCRIPT.parent / "stage-pr-comment.sh"
        (self.root / "figures").mkdir()
        (self.root / "figures" / "01.png").write_bytes(b"image")
        (self.root / "pr-comment.md").write_text("![Description](./figures/01.png)\n")
        result = subprocess.run(
            ["bash", str(stage_script), "--pr", "123", "--repo", "base/repo"],
            cwd=self.root, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertIn(b"--repo 'base/repo'", result.stdout)

    def test_staged_comment_rejects_non_numeric_pr(self):
        stage_script = SCRIPT.parent / "stage-pr-comment.sh"
        result = subprocess.run(
            ["bash", str(stage_script), "--pr", "123;other-command", "--repo", "base/repo"],
            cwd=self.root, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"--pr must be a positive number", result.stderr)
        self.assertNotIn(b"gh pr comment", result.stdout)


if __name__ == "__main__":
    unittest.main()
