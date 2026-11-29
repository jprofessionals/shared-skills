"""Code-only adapters: isolated configs, mocked CLIs, and fixture-owned workers."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[2] / "plugins/park/scripts/park-runtime.py"
spec = importlib.util.spec_from_file_location("park_runtime", SCRIPT)
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="park-runtime-test-")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.cwd = self.base / "project"
        self.cwd.mkdir()
        env = patch.dict(os.environ, {"CODEX_HOME": str(self.base / "codex"),
                                     "CLAUDE_CONFIG_DIR": str(self.base / "claude")})
        env.start()
        self.addCleanup(env.stop)
        self.runtime = r.Runtime("codex", str(self.cwd), "fixture", self.base / "no-socket", .5)
        self.addCleanup(self.runtime.close)

    def plan(self, entries):
        return {"schema": 1, "host": "codex", "repo": str(self.cwd),
                "session_id": "fixture", "items": entries}

    def checkpoint(self, entries):
        return r.state.initialize("codex", self.cwd, "fixture", self.plan(entries))

    def worker(self):
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
        def cleanup():
            if child.poll() is None:
                child.terminate()
            child.wait(timeout=5)
        self.addCleanup(cleanup)
        return child

    def job(self, child):
        entry = r.item("worker", "job", "process", r.process.identity(child.pid))
        entry["owned"] = True
        entry["restart"] = {"argv": [sys.executable, "-c", "import time; time.sleep(120)"],
                            "cwd": str(self.cwd)}
        return entry

    def test_immutable_plan_precedes_checkpoint(self):
        plan = self.plan([r.item("manual", "agent", "manual", {})])
        original = copy.deepcopy(plan)
        path = r.state.initialize("codex", self.cwd, "fixture", plan)
        self.assertEqual(json.loads((path.parent / "plan.json").read_text()), original)
        self.assertEqual(plan, original)
        self.assertNotIn("park", plan["items"][0])

    def test_interruption_before_checkpoint_has_no_effect(self):
        real = r.state.atomic_write
        def fail(path, value):
            if path.name == "checkpoint.json":
                raise OSError("interrupted")
            return real(path, value)
        with patch.object(r.state, "atomic_write", side_effect=fail):
            with self.assertRaises(OSError):
                self.checkpoint([])
        directory = r.state.destination("codex", self.cwd, "fixture")
        self.assertTrue((directory / "plan.json").is_file())
        self.assertFalse((directory / "checkpoint.json").exists())

    def test_missing_optional_tools_and_inventory_are_honest(self):
        with patch.object(r.shutil, "which", return_value=None), patch.object(r.codex, "Client", side_effect=ValueError("missing")):
            plan = r.inspect("codex", self.cwd, "fixture", self.base / "no")
        self.assertEqual(plan["capabilities"]["agent_mail"], "not installed")
        self.assertEqual({i["id"] for i in plan["items"]}, {"inventory:agents", "inventory:terminals"})
        self.assertTrue(plan["limitations"])

    def test_claude_does_not_claim_codex_inventory(self):
        with patch.object(r.shutil, "which", return_value=None), patch.object(r.codex, "Client") as client:
            plan = r.inspect("claude", self.cwd, "fixture", self.base / "no")
        client.assert_not_called()
        self.assertIn("no deterministic adapter", plan["capabilities"]["terminals"])

    def test_cross_project_host_session_and_ownership_rejected(self):
        for field, value in (("repo", str(self.base)), ("host", "claude"), ("session_id", "other")):
            plan = self.plan([])
            plan[field] = value
            with self.assertRaises(ValueError):
                r.prepare(plan, "codex", self.cwd, "fixture")
        entry = self.job(self.worker())
        entry.pop("owned")
        with self.assertRaises(ValueError):
            r.prepare(self.plan([entry]), "codex", self.cwd, "fixture")

    def test_registered_pid_is_bound_to_start_identity(self):
        child = self.worker()
        entry = self.job(child)
        entry["resource"] = {"pid": child.pid}
        plan = r.prepare(self.plan([entry]), "codex", self.cwd, "fixture")
        self.assertEqual(plan["items"][0]["resource"], r.process.identity(child.pid))

    def test_missing_restart_does_not_stop_worker_or_execute_command_text(self):
        child = self.worker()
        entry = self.job(child)
        del entry["restart"]
        entry["observed_command"] = "touch " + str(self.base / "unsafe")
        path = self.checkpoint([entry])
        result = r.execute(path, self.runtime, "park")
        self.assertEqual(result["outcomes"]["worker"], "pending")
        self.assertIsNone(child.poll())
        self.assertFalse((self.base / "unsafe").exists())

    @unittest.skipUnless(sys.platform == "linux" and hasattr(os, "pidfd_open"), "Linux pidfd required")
    def test_full_pause_resume_and_repeated_resume_only_own_worker(self):
        child = self.worker()
        path = self.checkpoint([self.job(child)])
        real_stop = r.process.stop
        def stop(resource, timeout):
            checkpoint = json.loads(path.read_text())
            self.assertEqual(checkpoint["items"][0]["park"]["status"], "in_progress")
            self.assertTrue((path.parent / "plan.json").is_file())
            real_stop(resource, timeout)
        with patch.object(r.process, "stop", side_effect=stop):
            self.assertTrue(r.execute(path, self.runtime, "park")["complete"])
        child.wait(timeout=5)
        self.assertTrue(r.execute(path, self.runtime, "restore")["complete"])
        record = json.loads(path.read_text())
        resource = json.loads(record["items"][0]["restore"]["resource_id"])
        self.addCleanup(lambda: r.process.stop(resource, 5) if r.process.present(resource) else None)
        self.assertTrue(r.process.present(resource))
        with patch.object(r.process, "start") as start:
            self.assertTrue(r.execute(path, self.runtime, "restore")["complete"])
            start.assert_not_called()
        self.assertEqual(path.read_text(), json.dumps(record, ensure_ascii=True, indent=2) + "\n")

    def test_partial_resume_keeps_unknown_agents_and_missing_integration_active(self):
        entries = [r.item("agent", "agent", "manual", {}),
                   r.item("role", "role", "agent-mail", {"project": "fixture", "role": "review", "agent": "codex/fixture"})]
        path = self.checkpoint(entries)
        with patch.object(r, "run", side_effect=FileNotFoundError("agent-mail unavailable")):
            result = r.execute(path, self.runtime, "restore")
        self.assertFalse(result["complete"])
        self.assertTrue(path.exists())
        self.assertEqual(set(result["outcomes"].values()), {"pending"})
        with self.assertRaises(ValueError):
            r.state.archive(path, json.loads(path.read_text())["revision"])

    def test_uncertain_start_is_never_blindly_repeated(self):
        entry = self.job(self.worker())
        path = self.checkpoint([entry])
        # Simulate confirmed old resource absence, followed by a lost start response.
        with patch.object(self.runtime, "original", return_value=False), patch.object(r.process, "start", side_effect=TimeoutError("lost reply")) as start:
            result = r.execute(path, self.runtime, "restore")
            self.assertEqual(result["outcomes"]["worker"], "unknown")
            result = r.execute(path, self.runtime, "restore")
            self.assertEqual(result["outcomes"]["worker"], "unknown")
            self.assertEqual(start.call_count, 1)

    def test_dead_old_restore_handle_cannot_mask_uncertain_new_start(self):
        entry = self.job(self.worker())
        path = self.checkpoint([entry])
        r.state.update(path, "park", "worker", "completed", "fixture absent", 0)
        dead = {"pid": 2147483647, "uid": os.getuid(), "start": "0", "boot": "fixture"}
        r.state.update(path, "restore", "worker", "unknown", "old returned handle", 1, json.dumps(dead))
        with patch.object(self.runtime, "original", return_value=False), patch.object(r.process, "start", side_effect=TimeoutError("new lost reply")) as start:
            r.execute(path, self.runtime, "restore")
            r.execute(path, self.runtime, "restore")
            self.assertEqual(start.call_count, 1)
            self.assertNotIn("resource_id", json.loads(path.read_text())["items"][0]["restore"])

    def test_alive_original_reused_without_claiming_it_stopped(self):
        child = self.worker()
        path = self.checkpoint([self.job(child)])
        with patch.object(r.process, "start") as start:
            result = r.execute(path, self.runtime, "restore")
        self.assertTrue(result["complete"])
        start.assert_not_called()
        self.assertEqual(json.loads(path.read_text())["items"][0]["park"]["status"], "pending")

    def test_agent_mail_release_acquire_and_conflicting_owner(self):
        entry = r.item("role", "role", "agent-mail", {"project": "fixture", "role": "review", "agent": "codex/fixture"})
        path = self.checkpoint([entry])
        owner = "codex/fixture"
        calls = []
        def cli(argv, cwd):
            nonlocal owner
            calls.append(argv)
            if argv[1] == "context":
                return json.dumps({"schema_version": 1, "agent": argv[argv.index("--agent-id") + 1],
                                   "roles": [{"role": "review", "owner": owner}]})
            self.assertEqual(argv[:2], ["agent-mail", "role"])
            owner = None if argv[2] == "release" else argv[argv.index("--agent-id") + 1]
            return ""
        with patch.object(r, "run", side_effect=cli):
            self.assertTrue(r.execute(path, self.runtime, "park")["complete"])
            owner = "codex/another"
            self.assertFalse(r.execute(path, self.runtime, "restore")["complete"])
            self.assertEqual(owner, "codex/another")
            owner = None
            self.runtime.sid = "new-session"
            self.assertTrue(r.execute(path, self.runtime, "restore")["complete"])
            self.assertEqual(owner, "codex/new-session")
            r.execute(path, self.runtime, "restore")
        self.assertEqual([x[2] for x in calls if x[1] == "role"], ["release", "acquire"])

    def test_dashboard_only_stops_rearms_watcher_never_archives_cards(self):
        path = self.checkpoint([r.item("dash", "integration", "dashboard", {"id": "fixture/only", "thread": "fixture"})])
        running, calls = True, []
        def cli(argv, cwd):
            nonlocal running
            calls.append(argv)
            if argv[2] == "status":
                return json.dumps({"running": running, "state": "watching" if running else "stopped"})
            running = argv[2] == "start"
            return ""
        with patch.object(r, "run", side_effect=cli):
            self.assertTrue(r.execute(path, self.runtime, "park")["complete"])
            self.assertTrue(r.execute(path, self.runtime, "restore")["complete"])
            r.execute(path, self.runtime, "restore")
        self.assertEqual([a[2] for a in calls if a[2] != "status"], ["stop", "start"])
        self.assertTrue(all(a[:2] == ["agent-dashboard", "codex-watch"] for a in calls))

    def test_dashboard_delivery_in_progress_is_not_rearmed(self):
        entry = r.item("dash", "integration", "dashboard", {"id": "fixture", "thread": "fixture"})
        with patch.object(r.dashboard, "status", return_value={"running": True, "state": "delivering"}):
            with self.assertRaises(ValueError):
                r.dashboard.observe(r.run, entry, "restore", self.cwd, "fixture")

    def test_codex_inventory_pagination_and_reused_handles(self):
        client = object.__new__(r.codex.Client)
        row = {"itemId": "item", "processId": "process", "cwd": str(self.cwd), "command": "sleep 120"}
        with patch.object(client, "call", side_effect=[{"data": [row], "nextCursor": "page"}, {"data": [], "nextCursor": None}]):
            self.assertEqual(client.terminals("fixture"), [row])
        resource = {"thread": "fixture", **row}
        with patch.object(client, "terminals", return_value=[{**row, "command": "different"}]):
            with self.assertRaises(ValueError):
                client.present(resource)
        with patch.object(client, "call", side_effect=[{"data": [row], "nextCursor": "page"}, {"data": [row]}]):
            with self.assertRaises(ValueError):
                client.terminals("fixture")

    def test_codex_stop_uses_single_handle_and_confirms_absence(self):
        client = object.__new__(r.codex.Client)
        resource = {"thread": "fixture", "processId": "only-this"}
        with patch.object(client, "present", side_effect=[True, False]), patch.object(client, "call", return_value={"terminated": True}) as call:
            client.stop(resource, .5)
        call.assert_called_once_with("thread/backgroundTerminals/terminate", {"threadId": "fixture", "processId": "only-this"})

    def test_new_session_does_not_duplicate_old_dashboard_watcher(self):
        entry = r.item("dash", "integration", "dashboard", {"id": "fixture", "thread": "old"})
        with patch.object(r.dashboard, "status", return_value={"running": True, "state": "watching"}):
            with self.assertRaisesRegex(ValueError, "old session watcher"):
                r.dashboard.observe(r.run, entry, "restore", self.cwd, "new")

    def test_inactive_dashboard_not_scheduled_to_start(self):
        with patch.object(r.shutil, "which", return_value=None), patch.object(r.codex, "Client", side_effect=ValueError("missing")), patch.object(r.dashboard, "status", return_value={"running": False, "state": "stopped"}):
            plan = r.inspect("codex", self.cwd, "fixture", self.base / "no", ["fixture"])
        self.assertFalse(any(i.get("adapter") == "dashboard" for i in plan["items"]))

    def test_unsupported_dashboard_stays_manual_without_blocking_plan(self):
        with patch.object(r.shutil, "which", return_value=None):
            plan = r.inspect("claude", self.cwd, "fixture", self.base / "no", ["fixture"])
        prepared = r.prepare(plan, "claude", self.cwd, "fixture")
        dashboards = [i for i in prepared["items"] if i["kind"] == "integration"]
        self.assertEqual(dashboards[0]["adapter"], "manual")

    def test_missing_native_identity_never_becomes_integration_owner(self):
        self.runtime.sid = "latest"
        entry = r.item("role", "role", "agent-mail", {})
        with self.assertRaisesRegex(ValueError, "actual current session"):
            self.runtime.observe(entry, "restore")

    def test_lost_role_action_response_reconciles_without_duplicate(self):
        entry = r.item("role", "role", "agent-mail", {"project": "fixture", "role": "review", "agent": "codex/fixture"})
        path = self.checkpoint([entry])
        r.state.update(path, "park", "role", "completed", "fixture role released", 0)
        owner, actions = None, []
        def cli(argv, cwd):
            nonlocal owner
            if argv[1] == "context":
                return json.dumps({"schema_version": 1, "agent": "codex/fixture", "roles": [{"role": "review", "owner": owner}]})
            actions.append(argv)
            owner = "codex/fixture"
            raise TimeoutError("response lost after successful acquire")
        with patch.object(r, "run", side_effect=cli):
            self.assertEqual(r.execute(path, self.runtime, "restore")["outcomes"]["role"], "unknown")
            self.assertTrue(r.execute(path, self.runtime, "restore")["complete"])
        self.assertEqual(len(actions), 1)

    def test_missing_capability_does_not_block_independent_item(self):
        child = self.worker()
        path = self.checkpoint([r.item("manual", "agent", "manual", {}), self.job(child)])
        result = r.execute(path, self.runtime, "restore")
        self.assertEqual(result["outcomes"], {"manual": "pending", "worker": "completed"})
        self.assertFalse(result["complete"])

    def test_plan_records_exact_recovery_commands_and_observed_kept_roles(self):
        context = {"schema_version": 1, "agent": "codex/fixture", "project": "fixture", "roles": [{"role": "review", "owner": "codex/fixture"}]}
        with patch.object(r.shutil, "which", return_value="fixture-cli"), patch.object(r.codex, "Client", side_effect=ValueError("missing")), patch.object(r.mail, "context", return_value=context):
            plan = r.inspect("codex", self.cwd, "fixture", self.base / "no", keep_role=True)
        self.assertEqual(plan["observations"]["owned_roles"][0]["role"], "review")
        self.assertFalse(any(i["kind"] == "role" for i in plan["items"]))
        prepared = r.prepare(plan, "codex", self.cwd, "fixture")
        command = prepared["recovery_commands"]["resume"]
        self.assertEqual(command[:4], [sys.executable, "-I", str(SCRIPT), "resume"])
        self.assertIn("--execute", command)
        self.assertEqual(command[command.index("--socket") + 1], str(self.base / "no"))
        self.assertIn(str(r.state.destination("codex", self.cwd, "fixture") / "checkpoint.json"), command)

    def test_two_executors_cannot_overlap(self):
        import fcntl
        path = self.checkpoint([r.item("manual", "agent", "manual", {})])
        before = path.read_bytes()
        with (path.parent / ".runtime.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaises(BlockingIOError):
                r.execute(path, self.runtime, "park")
        self.assertEqual(path.read_bytes(), before)

    @unittest.skipUnless(sys.platform == "linux" and hasattr(os, "pidfd_open"), "Linux pidfd required")
    def test_code_only_cli_plan_pause_resume_and_repeat(self):
        child = self.worker()
        job = self.job(child)
        job["resource"] = {"pid": child.pid}
        resources = self.base / "resources.json"
        resources.write_text(json.dumps({"context": "Only fixture worker in scope", "items": [job]}))
        plan = self.base / "plan.json"
        empty_path = self.base / "empty-bin"
        empty_path.mkdir()
        env = dict(os.environ, PATH=str(empty_path))
        common = ["--host", "codex", "--cwd", str(self.cwd), "--session", "fixture",
                  "--socket", str(self.base / "no-socket")]
        def cli(operation, *arguments):
            result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), operation, *common, *arguments], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        cli("plan", "--resources", str(resources), "--output", str(plan))
        paused = cli("pause", "--plan", str(plan), "--execute")
        self.assertEqual(paused["outcomes"]["worker"], "completed")
        child.wait(timeout=5)
        path = Path(paused["checkpoint"])
        cli("resume", "--state", str(path), "--execute")
        restored = json.loads(path.read_text())["items"][-1]["restore"]
        resource = json.loads(restored["resource_id"])
        self.addCleanup(lambda: r.process.stop(resource, 5) if r.process.present(resource) else None)
        self.assertTrue(r.process.present(resource))
        repeated = cli("resume", "--state", str(path), "--execute")
        self.assertFalse(repeated["complete"])  # Unknown host inventories stay active.
        self.assertEqual(json.loads(path.read_text())["items"][-1]["restore"], restored)

    def test_recorded_bare_pid_is_not_rebound_to_a_new_process(self):
        child = self.worker()
        entry = self.job(child)
        entry["resource"] = {"pid": child.pid}
        path = self.checkpoint([entry])
        with patch.object(r.process, "stop") as stop:
            result = r.execute(path, self.runtime, "park")
        stop.assert_not_called()
        self.assertEqual(result["outcomes"]["worker"], "pending")
        self.assertIsNone(child.poll())

    def test_corrupt_checkpoint_id_cannot_escape_log_directory(self):
        path = self.checkpoint([self.job(self.worker())])
        record = json.loads(path.read_text())
        record["items"][0]["id"] = "../escape"
        r.state.atomic_write(path, record)
        with patch.object(r.process, "start") as start:
            with self.assertRaises(ValueError):
                r.execute(path, self.runtime, "restore")
        start.assert_not_called()

    def test_uncertain_returned_live_handle_is_reconciled_without_start(self):
        original = self.worker()
        path = self.checkpoint([self.job(original)])
        original.terminate()
        original.wait(timeout=5)
        r.state.update(path, "park", "worker", "completed", "original exit observed", 0)
        replacement = self.worker()
        handle = json.dumps(r.process.identity(replacement.pid))
        r.state.update(path, "restore", "worker", "unknown", "reply recorded; completion interrupted", 1, handle)
        with patch.object(r.process, "start") as start, patch.object(self.runtime, "original", side_effect=ValueError("old host unavailable")):
            self.assertTrue(r.execute(path, self.runtime, "restore")["complete"])
        start.assert_not_called()

    def test_confirmed_codex_stop_restarts_without_old_thread(self):
        entry = r.item("terminal:0", "job", "codex", {"thread": "fixture", "itemId": "item",
                                                      "processId": "process", "command": "sleep 120",
                                                      "cwd": str(self.cwd)})
        entry["restart"] = {"argv": [sys.executable, "-c", "import time; time.sleep(120)"],
                            "cwd": str(self.cwd)}
        replacement = json.dumps(r.process.identity(self.worker().pid))
        unloaded = patch.object(self.runtime, "original", side_effect=ValueError("thread not loaded"))
        # Unconfirmed stop: the old thread must still answer before anything starts.
        path = self.checkpoint([copy.deepcopy(entry)])
        with unloaded, patch.object(r.process, "start", return_value=replacement) as start:
            self.assertFalse(r.execute(path, self.runtime, "restore")["complete"])
        start.assert_not_called()
        # Confirmed stop: a restart from a fresh session no longer needs the old thread.
        r.state.update(path, "park", "terminal:0", "completed", "terminal exit confirmed",
                       json.loads(path.read_text())["revision"])
        with unloaded, patch.object(r.process, "start", return_value=replacement) as start:
            self.assertTrue(r.execute(path, self.runtime, "restore")["complete"])
            self.assertTrue(r.execute(path, self.runtime, "restore")["complete"])
        start.assert_called_once()

    def test_cli_requires_explicit_execute_and_isolated_imports_work(self):
        result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), "resume", "--host", "codex", "--cwd", str(self.cwd)], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("explicit --execute", result.stderr)


if __name__ == "__main__":
    unittest.main()
