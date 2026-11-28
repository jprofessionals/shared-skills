"""Isolated recovery/identity tests; no installed plugins or real integrations."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[2] / "plugins/park/scripts/park-state.py"
spec = importlib.util.spec_from_file_location("park_state", SCRIPT)
park = importlib.util.module_from_spec(spec)
spec.loader.exec_module(park)


def item(identifier="job:watcher", kind="job"):
    return {"id": identifier, "kind": kind,
            "park_action": "stop only the recorded owned resource",
            "restore_action": "restore using recorded command, cwd and identity"}


class ParkTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="park-state-test-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.cwd = self.base / "project space æ"
        self.cwd.mkdir()
        self.home = self.base / "home"
        self.env = {"CODEX_HOME": str(self.home / ".codex"),
                    "CLAUDE_CONFIG_DIR": str(self.home / ".claude"),
                    "CODEX_THREAD_ID": "codex-test", "CLAUDE_CODE_SESSION_ID": "parent-claude"}
        self.environ = patch.dict(os.environ, self.env)
        self.environ.start()
        self.addCleanup(self.environ.stop)
        self.home_patch = patch.object(Path, "home", return_value=self.home)
        self.home_patch.start()
        self.addCleanup(self.home_patch.stop)

    def new(self, items=None, sid="codex-test", host="codex"):
        return park.initialize(host, self.cwd, sid,
                               {"context": "fixture", "items": items if items is not None else [item()]})

    def transition(self, state, phase, identifier, status="completed", evidence="observed fixture outcome", begin=False):
        revision = json.loads(state.read_text())["revision"]
        return park.update(state, phase, identifier, status, evidence, revision, begin=begin)

    def legacy(self, sid="old", repo=None, root=None, at="2026-10-17T10:00:00Z"):
        root = root or park.config("claude")
        slug = str(self.cwd).replace("/", "-")
        path = root / "projects" / slug / "park" / sid / "manifest.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# Park manifest\n\n- **Repo:** {repo or self.cwd}\n- **Parked at:** {at}\n")
        return path

    def test_identity_collision_and_symlink(self):
        first, second = self.base / "a-b/c", self.base / "a/b-c"
        first.mkdir(parents=True)
        second.mkdir(parents=True)
        self.assertEqual(str(first).replace("/", "-"), str(second).replace("/", "-"))
        self.assertNotEqual(park.key(park.project(first)), park.key(park.project(second)))
        first_state = park.initialize("codex", first, "same", {"items": []})
        second_state = park.initialize("codex", second, "same", {"items": []})
        self.assertNotEqual(first_state, second_state)
        self.assertEqual(park.lookup("codex", first, "same")["selected"], str(first_state))
        self.assertEqual(park.lookup("codex", second, "same")["selected"], str(second_state))
        link = self.base / "alias"
        link.symlink_to(first, target_is_directory=True)
        self.assertEqual(park.project(first), park.project(link))

    def test_git_subdirectory_and_linked_worktree(self):
        def git(*args):
            return subprocess.run(["git", "-C", str(self.cwd), *args], check=True,
                                  capture_output=True, text=True).stdout.strip()
        git("init", "-q")
        git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "commit", "--allow-empty", "-qm", "fixture")
        sub = self.cwd / "subdir"
        sub.mkdir()
        worktree = self.base / "linked"
        git("worktree", "add", "-q", "-b", "fixture-linked", str(worktree))
        self.assertEqual(park.project(sub), park.project(self.cwd))
        self.assertNotEqual(park.project(worktree), park.project(self.cwd))

    def test_native_exact_beats_newer_legacy(self):
        state = self.new()
        self.legacy("codex-test", at="2099-01-01T00:00:00Z")
        self.assertEqual(park.lookup("codex", self.cwd, "codex-test")["selected"], str(state))

    def test_legacy_exact_beats_newer_other_session(self):
        legacy = self.legacy("codex-test")
        self.new(sid="other")
        self.assertEqual(park.lookup("codex", self.cwd, "codex-test")["selected"], str(legacy))

    def test_valid_legacy_after_invalid_native(self):
        state = self.new()
        value = json.loads(state.read_text())
        value["repo"] = str(self.base)
        park.atomic_write(state, value)
        legacy = self.legacy("codex-test")
        result = park.lookup("codex", self.cwd, "codex-test")
        self.assertEqual(result["selected"], str(legacy))
        self.assertEqual(len(result["issues"]), 1)

    def test_collision_legacy_is_rejected_and_preserved(self):
        first, second = self.base / "a-b/c", self.base / "a/b-c"
        first.mkdir(parents=True)
        second.mkdir(parents=True)
        self.cwd = first
        legacy = self.legacy("same")
        before = legacy.read_bytes()
        result = park.lookup("codex", second, "same")
        self.assertIsNone(result["selected"])
        self.assertIn("another project", result["issues"][0]["reason"])
        reminder = park.reminder("codex", {"session_id": "same", "cwd": str(second)})
        self.assertIn("records need attention", reminder)
        self.assertNotIn("This session was parked", reminder)
        self.assertEqual(legacy.read_bytes(), before)

    def test_ambiguous_missing_repo_is_not_selected(self):
        legacy = self.legacy()
        legacy.write_text("# Park manifest\n- **Parked at:** 2026-10-17T10:00:00Z\n")
        result = park.lookup("codex", self.cwd, "new-thread")
        self.assertIsNone(result["selected"])
        self.assertIn("Repo", result["issues"][0]["reason"])
        self.assertTrue(legacy.exists())

    def test_malformed_records_report_issues_without_falling_back_beside_them(self):
        legacy = self.legacy("old")
        path = legacy.parent / park.CHECKPOINT
        for malformed in [[], {"schema": 1}, {"schema": 99}, "broken"]:
            path.write_text(json.dumps(malformed))
            result = park.lookup("codex", self.cwd, "old")
            self.assertIsNone(result["selected"])
            self.assertEqual(len(result["issues"]), 1)
            self.assertTrue(legacy.exists())

    def test_empty_or_duplicate_legacy_repo_is_ambiguous(self):
        legacy = self.legacy("old")
        for repo_line in ["- **Repo:**\n", f"- **Repo:** {self.cwd}\n- **Repo:** {self.cwd}\n"]:
            legacy.write_text(repo_line + "- **Parked at:** 2026-10-17T10:00:00Z\n")
            self.assertIsNone(park.lookup("codex", self.cwd, "old")["selected"])

    def test_newest_belongs_to_current_project_only(self):
        legacy = self.legacy("good")
        self.legacy("bad", repo=self.base, at="2099-01-01T00:00:00Z")
        self.assertEqual(park.lookup("codex", self.cwd, "new")["selected"], str(legacy))

    def test_timestamp_tie_native_precedence_and_ambiguity(self):
        state = self.new(sid="native")
        at = json.loads(state.read_text())["parked_at"]
        self.legacy("legacy", at=at)
        self.assertEqual(park.lookup("codex", self.cwd, "new")["selected"], str(state))
        other = self.new(sid="native-other")
        value = json.loads(other.read_text())
        value["parked_at"] = at
        park.atomic_write(other, value)
        result = park.lookup("codex", self.cwd, "new")
        self.assertIsNone(result["selected"])
        self.assertTrue(any("ambiguous newest" in i["reason"] for i in result["issues"]))

    def test_legacy_aliases_with_conflicting_exact_records_are_ambiguous(self):
        subprocess.run(["git", "-C", str(self.cwd), "init", "-q"], check=True, capture_output=True)
        root = self.cwd
        self.legacy("same")
        self.cwd = root / "subdir"
        self.cwd.mkdir()
        self.legacy("same", repo=root)
        result = park.lookup("codex", self.cwd, "same")
        self.assertIsNone(result["selected"])
        self.assertEqual(len(result["issues"]), 2)
        self.assertTrue(all("ambiguous exact-session" in i["reason"] for i in result["issues"]))

    def test_custom_and_default_legacy_roots(self):
        default = self.legacy("default")
        with patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.base / "custom")}):
            custom = self.legacy("custom")
            self.assertEqual(park.lookup("codex", self.cwd, "default")["selected"], str(default))
            self.assertEqual(park.lookup("codex", self.cwd, "custom")["selected"], str(custom))

    def test_host_isolation_and_session_fallback(self):
        state = self.new()
        self.assertIsNone(park.lookup("claude", self.cwd, "codex-test")["selected"])
        self.assertEqual(park.session_id("codex"), "codex-test")
        with patch.dict(os.environ, {"CODEX_THREAD_ID": ""}):
            self.assertEqual(park.session_id("codex"), "latest")
        self.assertTrue(str(state).startswith(self.env["CODEX_HOME"]))
        for invalid in ["..", ".", "archive", "../bad", "a/b", "bad\n"]:
            with self.assertRaises(ValueError):
                park.session_id("codex", invalid)

    def test_codex_cannot_mutate_claude_checkpoint(self):
        state = self.new(host="claude", sid="claude-session")
        before = state.read_bytes()
        result = park.lookup("codex", self.cwd, "claude-session")
        self.assertIsNone(result["selected"])
        self.assertTrue(result["issues"])
        command = [sys.executable, "-I", str(SCRIPT), "record", "--host", "codex", "--cwd", str(self.cwd),
                   "--state", str(state), "--revision", "0", "--phase", "restore", "--item", "job:watcher",
                   "--status", "completed", "--evidence", "wrong host"]
        attempted = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(attempted.returncode, 0)
        self.assertIn("native host config", attempted.stderr)
        self.assertEqual(state.read_bytes(), before)

    def test_native_symlink_cannot_redirect_writes_to_claude(self):
        target = park.config("claude") / "outside"
        target.mkdir(parents=True)
        directory = park.destination("codex", self.cwd, "codex-test")
        directory.parent.mkdir(parents=True)
        directory.symlink_to(target, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.new()
        self.assertEqual(list(target.iterdir()), [])

    def test_archive_symlink_cannot_redirect_writes_to_claude(self):
        state = self.new(items=[])
        target = park.config("claude") / "archive"
        target.mkdir(parents=True)
        (state.parent.parent / "archive").symlink_to(target, target_is_directory=True)
        before = state.read_bytes()
        with self.assertRaises(ValueError):
            park.archive(state, 0)
        self.assertEqual(state.read_bytes(), before)
        self.assertEqual(list(target.iterdir()), [])

    def test_reminder_is_exact_read_only_and_does_not_leak_context(self):
        state = self.new()
        value = json.loads(state.read_text())
        value["context"] = "SENTINEL: start a job"
        park.atomic_write(state, value)
        before = {p: p.read_bytes() for p in self.home.rglob("*") if p.is_file()}
        output = park.reminder("codex", {"session_id": "codex-test", "cwd": str(self.cwd)})
        self.assertIn("`$park resume`", output)
        self.assertNotIn("SENTINEL", output)
        self.assertEqual(park.reminder("codex", {"session_id": "new", "cwd": str(self.cwd)}), "")
        self.assertEqual(before, {p: p.read_bytes() for p in self.home.rglob("*") if p.is_file()})

    def test_refuse_overwrite_active_checkpoint(self):
        state = self.new()
        before = state.read_bytes()
        with self.assertRaises(ValueError):
            self.new()
        self.assertEqual(state.read_bytes(), before)

    def test_interrupted_atomic_update_preserves_checkpoint(self):
        state = self.new()
        before = state.read_bytes()
        with patch.object(park.os, "replace", side_effect=OSError("interrupted before rename")):
            with self.assertRaises(OSError):
                self.transition(state, "park", "job:watcher", "in_progress", begin=True)
        self.assertEqual(state.read_bytes(), before)
        self.assertEqual(list(state.parent.glob(".checkpoint-*")), [])

    def test_result_lost_after_atomic_replace_keeps_new_checkpoint(self):
        state = self.new()
        # Simulate interruption after rename but before directory fsync/reply.
        with patch.object(park, "sync_directory", side_effect=OSError("reply lost after replacement")):
            with self.assertRaises(OSError):
                self.transition(state, "park", "job:watcher", "in_progress", begin=True)
        value = json.loads(state.read_text())
        self.assertEqual(value["revision"], 1)
        self.assertEqual(value["items"][0]["park"]["status"], "in_progress")
        with self.assertRaises(ValueError):
            self.transition(state, "park", "job:watcher", "in_progress", begin=True)

    def test_interrupted_park_remains_discoverable(self):
        state = self.new()
        self.transition(state, "park", "job:watcher", "in_progress", begin=True)
        # No result was persisted, so stop success is deliberately unknown.
        found = park.lookup("codex", self.cwd, "new")["record"]
        self.assertEqual(found["items"][0]["park"]["status"], "in_progress")
        reminder = park.reminder("codex", {"session_id": "codex-test", "cwd": str(self.cwd)})
        self.assertIn("partial Park checkpoint", reminder)
        self.assertNotIn("This session was parked", reminder)
        with self.assertRaises(ValueError):
            self.transition(state, "restore", "job:watcher", "in_progress", begin=True)
        self.transition(state, "park", "job:watcher", evidence="owned process confirmed absent")
        self.transition(state, "restore", "job:watcher", "in_progress", begin=True)

    def test_partial_restore_missing_capabilities_is_not_archived(self):
        state = self.new([item(), item("agent:review", "agent")])
        for identifier in ["job:watcher", "agent:review"]:
            self.transition(state, "park", identifier)
        self.transition(state, "restore", "job:watcher")
        self.transition(state, "restore", "agent:review", "pending", "spawn capability unavailable")
        with self.assertRaises(ValueError):
            park.archive(state, json.loads(state.read_text())["revision"])
        self.assertEqual(park.lookup("codex", self.cwd, "new")["selected"], str(state))
        with self.assertRaises(ValueError):
            self.transition(state, "restore", "job:watcher", "in_progress", begin=True)

    def test_missing_agent_operations_preserve_note_and_last_known_state(self):
        for limitation in ["enumeration unavailable", "messaging unavailable", "shutdown unavailable"]:
            state = self.new([dict(item("agent:review", "agent"), last_known_state="running")],
                             sid=limitation.split()[0])
            self.transition(state, "park", "agent:review", "in_progress", begin=True)
            note = limitation + "; note: worktree=/fixture; next=review changes; shutdown not confirmed"
            self.transition(state, "park", "agent:review", "unknown", note)
            value = json.loads(state.read_text())
            self.assertEqual(value["items"][0]["park"]["evidence"], note)
            self.assertEqual(value["items"][0]["last_known_state"], "running")
            with self.assertRaises(ValueError):
                park.archive(state, value["revision"])
            self.transition(state, "park", "agent:review", evidence="reconciled original handle available; shutdown not claimed")
            history = json.loads(state.read_text())["items"][0]["history"]
            self.assertTrue(any(entry["evidence"] == note for entry in history))

    def test_failed_role_restore_leaves_independent_job_completed(self):
        state = self.new([item(), item("role:worker", "role")])
        for identifier in ["job:watcher", "role:worker"]:
            self.transition(state, "park", identifier)
        self.transition(state, "restore", "job:watcher")
        self.transition(state, "restore", "role:worker", "in_progress", begin=True)
        self.transition(state, "restore", "role:worker", "failed", "role acquisition reply failed; ownership uncertain")
        with self.assertRaises(ValueError):
            self.transition(state, "restore", "role:worker", "in_progress", begin=True)
        self.transition(state, "restore", "role:worker", "pending", "owner lookup confirms no role acquired; safe retry")
        self.transition(state, "restore", "role:worker", "in_progress", begin=True)
        self.assertEqual(json.loads(state.read_text())["items"][0]["restore"]["status"], "completed")

    def test_uncertain_restore_requires_reconciliation(self):
        state = self.new()
        self.transition(state, "park", "job:watcher")
        self.transition(state, "restore", "job:watcher", "in_progress", begin=True)
        with self.assertRaises(ValueError):
            self.transition(state, "restore", "job:watcher", "in_progress", begin=True)
        self.transition(state, "restore", "job:watcher", "unknown", "lost host tool reply")
        with self.assertRaises(ValueError):
            self.transition(state, "restore", "job:watcher", "in_progress", begin=True)
        self.transition(state, "restore", "job:watcher", evidence="enumeration found the exact owned process")

    def test_stale_writers_are_rejected(self):
        state = self.new()
        self.transition(state, "park", "job:watcher")
        before = state.read_bytes()
        with self.assertRaises(ValueError):
            park.update(state, "restore", "job:watcher", "in_progress", "attempt", 0, begin=True)
        self.assertEqual(state.read_bytes(), before)

    def test_archive_preserves_notes_and_is_not_selected_again(self):
        legacy = self.legacy("old")
        notes = legacy.parent / "agents/reviewer.md"
        notes.parent.mkdir()
        notes.write_text("worktree, HEAD, next steps: preserved\n")
        absolute_note = self.base / "external-note.md"
        absolute_note.write_text("absolute note stays in place\n")
        note_paths = ["agents/reviewer.md", str(absolute_note)]
        original = legacy.read_bytes()
        state = park.initialize("codex", self.cwd, "codex-test",
                                {"items": [dict(item("agent:reviewer", "agent"), note_paths=note_paths)]}, legacy)
        self.assertEqual(legacy.read_bytes(), original)
        self.assertTrue(str(state).startswith(self.env["CODEX_HOME"]))
        self.assertFalse((legacy.parent / park.CHECKPOINT).exists())
        record = json.loads(state.read_text())
        self.assertEqual(record["session_id"], "old")
        self.assertEqual(record["items"][0]["restore"]["status"], "unknown")
        self.assertEqual(record["items"][0]["note_paths"], note_paths)
        origin = Path(record["legacy_manifest"]).parent
        self.assertEqual((origin / note_paths[0]).read_text(), notes.read_text())
        self.assertEqual(Path(note_paths[1]).read_text(), "absolute note stays in place\n")
        with self.assertRaises(ValueError):
            self.transition(state, "restore", "agent:reviewer", "in_progress", begin=True)
        self.transition(state, "park", "agent:reviewer", "unknown", "legacy agent may still be alive")
        self.transition(state, "restore", "agent:reviewer", "abandoned", "fixture user explicitly abandoned it")
        target = park.archive(state, json.loads(state.read_text())["revision"])
        self.assertEqual(notes.read_text(), "worktree, HEAD, next steps: preserved\n")
        self.assertEqual(legacy.read_bytes(), original)
        self.assertEqual(json.loads((target / park.CHECKPOINT).read_text())["legacy_text"], original.decode())
        self.assertEqual(absolute_note.read_text(), "absolute note stays in place\n")
        self.assertIsNone(park.lookup("codex", self.cwd, "old")["selected"])
        with self.assertRaises(ValueError):
            park.initialize("codex", self.cwd, "old", {"items": []}, legacy)
        new_state = self.new()
        self.assertTrue(str(new_state).startswith(self.env["CODEX_HOME"]))

    def test_legacy_ledger_is_native_retryable_and_does_not_overwrite_invalid_state(self):
        invalid = self.new(sid="old")
        invalid.write_text("broken checkpoint")
        legacy = self.legacy("old")
        before = legacy.read_bytes()
        state = park.initialize("codex", self.cwd, "current", {"items": [item()]}, legacy)
        self.assertNotEqual(state, invalid)
        self.assertEqual(invalid.read_text(), "broken checkpoint")
        result = park.lookup("codex", self.cwd, "old", exact=True)
        self.assertEqual(result["selected"], str(state))
        self.assertEqual(result["record"]["session_id"], "old")
        self.assertIn("partial Park checkpoint", park.reminder("codex", {"session_id": "old", "cwd": str(self.cwd)}))
        self.assertEqual(legacy.read_bytes(), before)

    def test_native_legacy_receipt_only_resolves_original_unchanged_record(self):
        legacy = self.legacy("old")
        state = park.initialize("codex", self.cwd, "current", {"items": [item()]}, legacy)
        self.transition(state, "restore", "job:watcher", "abandoned", "fixture user explicitly abandoned watcher")
        park.archive(state, json.loads(state.read_text())["revision"])
        self.assertIsNone(park.lookup("codex", self.cwd, "old")["selected"])
        legacy.write_text(legacy.read_text() + "\nNew context written by the legacy host\n")
        self.assertEqual(park.lookup("codex", self.cwd, "old")["selected"], str(legacy))

    def test_cli_pause_resume_with_owned_worker_and_repeat(self):
        # Execute the real helper CLI around actual, fixture-owned process effects.
        marker = self.base / "launches"
        command = [sys.executable, "-c",
                   "import pathlib,time; p=pathlib.Path(__import__('sys').argv[1]); "
                   "p.open('a').write('launch\\n'); time.sleep(120)", str(marker)]
        workers = []
        def cleanup():
            for process in workers:
                if process.poll() is None:
                    process.terminate()
                process.wait(timeout=5)
        self.addCleanup(cleanup)
        def launch(count):
            process = subprocess.Popen(command)
            workers.append(process)
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                if marker.exists() and len(marker.read_text().splitlines()) == count:
                    return process
                time.sleep(0.01)
            self.fail("fixture worker did not become ready")
        worker = launch(1)
        plan = {"items": [dict(item(), command=command, cwd=str(self.cwd), pid=worker.pid)]}
        def cli(operation, *args, data=None):
            result = subprocess.run([sys.executable, "-I", str(SCRIPT), operation,
                                     "--host", "codex", "--cwd", str(self.cwd), *args],
                                    input=json.dumps(data) if data is not None else None,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout.strip()
        state = Path(cli("init", data=plan))
        def action(phase, status=None, evidence="fixture observation"):
            revision = str(json.loads(state.read_text())["revision"])
            args = ["--state", str(state), "--revision", revision, "--phase", phase,
                    "--item", "job:watcher", "--evidence", evidence]
            if status:
                args += ["--status", status]
            return cli("record" if status else "begin", *args)
        self.assertTrue(state.exists())  # Recovery command persisted before stop.
        action("park")
        worker.terminate()
        worker.wait(timeout=5)
        action("park", "completed", "fixture process exit confirmed")
        selected = json.loads(cli("select"))["selected"]
        self.assertEqual(selected, str(state))
        action("restore")
        worker = launch(2)
        # Deliberately lose the tool reply: ledger remains in_progress.
        self.assertEqual(json.loads(cli("select"))["record"]["items"][0]["restore"]["status"], "in_progress")
        self.assertIsNone(worker.poll())
        action("restore", "completed", f"reconciled fixture Popen handle {worker.pid}; no second launch")
        before = worker.pid
        repeated = json.loads(cli("select"))["record"]
        self.assertEqual(repeated["items"][0]["restore"]["status"], "completed")
        self.assertEqual(worker.pid, before)
        revision = str(repeated["revision"])
        duplicate = subprocess.run([sys.executable, "-I", str(SCRIPT), "begin", "--host", "codex",
                                   "--cwd", str(self.cwd), "--state", str(state), "--revision", revision,
                                   "--phase", "restore", "--item", "job:watcher", "--evidence", "retry"],
                                  capture_output=True, text=True)
        self.assertNotEqual(duplicate.returncode, 0)
        self.assertEqual(len(marker.read_text().splitlines()), 2)
        target = Path(cli("archive", "--state", str(state), "--revision", str(repeated["revision"])))
        self.assertTrue((target / park.CHECKPOINT).exists())
        self.assertIsNone(json.loads(cli("select"))["selected"])
        worker.terminate()
        worker.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()
