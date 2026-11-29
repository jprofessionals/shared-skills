#!/usr/bin/env python3
"""Explicit, optional resource adapters. Never called by the resume hook."""
import argparse
import copy
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


state = load("park_state", ROOT / "park-state.py")
process = load("park_process", ROOT / "adapters/process.py")
codex = load("park_codex", ROOT / "adapters/codex.py")
mail = load("park_mail", ROOT / "adapters/agent_mail.py")
dashboard = load("park_dashboard", ROOT / "adapters/dashboard.py")


def run(argv, cwd):
    result = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=15)
    if result.returncode:
        # Do not copy arbitrary CLI output (possibly containing secrets) into plans.
        raise ValueError(argv[0] + " failed with exit " + str(result.returncode))
    return result.stdout


def socket_path():
    return state.config("codex") / "app-server-control/app-server-control.sock"


def item(identifier, kind, adapter, resource):
    return {"id": identifier, "kind": kind, "adapter": adapter, "resource": resource,
            "park_action": "Confirm the recorded resource is settled using " + adapter,
            "restore_action": "Reconcile evidence and restore the recorded resource using " + adapter}


def inspect(host, cwd, sid, socket, dashboards=(), keep_role=False):
    result = {"schema": 1, "host": host, "repo": state.project(cwd), "session_id": sid,
              "generated_at": state.now(), "context": "", "capabilities": {},
              "limitations": [], "observations": {}, "items": []}
    if host == "codex":
        result["codex_socket"] = str(Path(socket).resolve())
    capabilities, limits, items = result["capabilities"], result["limitations"], result["items"]
    capabilities["agents"] = "host tools only; no script adapter implemented"
    items.append(item("inventory:agents", "command", "manual", {}))
    items[-1]["park_action"] = "Use exposed host tools to enumerate/checkpoint agents; record unknowns"
    items[-1]["restore_action"] = "Use host tools to reconcile/restore every recorded agent"
    if host == "codex" and sid != "latest":
        client = None
        try:
            client = codex.Client(socket)
            rows = client.terminals(sid)
            capabilities["terminals"] = "Codex experimental backgroundTerminals API"
            for n, row in enumerate(rows):
                resource = {k: row[k] for k in ("itemId", "processId", "command", "cwd")}
                resource["thread"] = sid
                entry = item("terminal:" + str(n), "job", "codex", resource)
                entry["observed_command"] = row["command"]  # Historical data, never shell input.
                items.append(entry)
        except Exception as error:
            capabilities["terminals"] = "unavailable: " + type(error).__name__
            limits.append("Terminal inventory unknown; supply last known handles through host tools")
            items.append(item("inventory:terminals", "command", "manual", {}))
        finally:
            if client:
                client.close()
    else:
        capabilities["terminals"] = "no deterministic adapter for this host/session"
        items.append(item("inventory:terminals", "command", "manual", {}))
    agent = host + "/" + sid
    capabilities["agent_mail"] = "not installed"
    if shutil.which("agent-mail") and sid != "latest":
        try:
            context = mail.context(run, agent, cwd)
            capabilities["agent_mail"] = "context schema 1"
            result["observations"]["owned_roles"] = [
                {"project": context["project"], "role": role["role"], "agent": agent}
                for role in context["roles"] if role.get("owner") == agent]
            if not keep_role:
                for n, role in enumerate(context["roles"]):
                    if role.get("owner") == agent:
                        items.append(item("role:" + str(n), "role", "agent-mail",
                                          {"project": context["project"], "role": role["role"], "agent": agent}))
            else:
                limits.append("Role retention requested; roles were not scheduled for release")
        except Exception as error:
            capabilities["agent_mail"] = "unavailable: " + type(error).__name__
            limits.append("Installed Agent Mail could not be inspected; role ownership unknown")
            items.append(item("inventory:roles", "command", "manual", {}))
    for n, identifier in enumerate(dashboards):
        entry = item("dashboard:" + str(n), "integration", "dashboard",
                     {"id": identifier, "thread": sid})
        try:
            if host != "codex" or sid == "latest":
                raise ValueError("only Codex watcher lifecycle is implemented")
            entry["observed"] = dashboard.status(run, entry["resource"], cwd)
            result["observations"].setdefault("dashboards", []).append(
                {"id": identifier, "thread": sid, **entry["observed"]})
            if entry["observed"]["running"]:
                items.append(entry)
        except Exception as error:
            if host != "codex" or sid == "latest":
                entry["adapter"] = "manual"
            items.append(entry)
            limits.append("Dashboard " + identifier + " inventory unknown: " + type(error).__name__)
    limits.append("Inventory covers the loaded session, not arbitrary system processes or external schedulers")
    return result


def validate_resource(entry, host, sid, register=False):
    adapter, resource = entry.get("adapter", "manual"), entry.get("resource", {})
    if not isinstance(resource, dict):
        raise ValueError("resource must be an object")
    if adapter == "process":
        if entry.get("owned") is not True:
            raise ValueError("registered processes require explicit owned: true")
        if register and "pid" in resource and "start" not in resource:
            resource = process.identity(resource["pid"])
            if resource is None:
                raise ValueError("registered process no longer exists")
            entry["resource"] = resource
        if set(resource) != {"pid", "start", "boot", "uid"}:
            raise ValueError("process needs its recorded boot/start/UID identity, not a bare PID")
        if resource.get("uid") != os.getuid():
            raise ValueError("registered process is not owned by this user")
    elif adapter == "codex" and (host != "codex" or resource.get("thread") != sid or sid == "latest"):
        raise ValueError("Codex terminal belongs to another session")
    elif adapter == "agent-mail" and resource.get("agent") != host + "/" + sid:
        raise ValueError("Agent Mail resource belongs to another session")
    elif adapter == "dashboard" and (host != "codex" or resource.get("thread") != sid or sid == "latest"):
        raise ValueError("dashboard watcher belongs to another session or unsupported host")
    elif adapter not in {"process", "codex", "agent-mail", "dashboard", "manual"}:
        raise ValueError("unsupported adapter: " + str(adapter))


def prepare(plan, host, cwd, sid):
    plan = copy.deepcopy(plan)
    if plan.get("schema") != 1 or plan.get("host") != host or plan.get("repo") != state.project(cwd):
        raise ValueError("plan schema, host or canonical project does not match")
    if plan.get("session_id") != sid:
        raise ValueError("plan belongs to another session")
    state.plan_items(copy.deepcopy(plan["items"]))
    for entry in plan["items"]:
        validate_resource(entry, host, sid, register=True)
    checkpoint = state.destination(host, cwd, sid) / state.CHECKPOINT
    base = [sys.executable, "-I", str(ROOT / "park-runtime.py")]
    common = ["--host", host, "--cwd", state.project(cwd), "--session", sid,
              "--state", str(checkpoint), "--execute"]
    if plan.get("codex_socket"):
        if host != "codex" or not Path(plan["codex_socket"]).is_absolute():
            raise ValueError("Codex socket must be an absolute path on the Codex host")
        common += ["--socket", plan["codex_socket"]]
    plan["recovery_commands"] = {"continue_pause": base + ["pause"] + common,
                                 "resume": base + ["resume"] + common}
    return plan


class Runtime:
    def __init__(self, host, cwd, sid, socket, timeout=5):
        self.host, self.cwd, self.sid = host, cwd, sid
        self.socket, self.timeout, self.client = socket, timeout, None

    def close(self):
        if self.client:
            self.client.close()

    def codex(self):
        if self.host != "codex":
            raise ValueError("Codex adapter unavailable on this host")
        if self.client is None:
            self.client = codex.Client(self.socket)
        return self.client

    def original(self, entry):
        if entry["adapter"] == "process":
            return process.present(entry["resource"])
        return self.codex().present(entry["resource"])

    def observe(self, entry, phase):
        adapter = entry.get("adapter", "manual")
        if adapter in {"agent-mail", "dashboard"} and self.sid == "latest":
            raise ValueError("actual current session identity unavailable; do not use latest for integrations")
        if adapter in {"process", "codex"}:
            if phase == "park":
                return "pending" if self.original(entry) else "completed"
            restored = process.restored(entry)
            if restored != "pending":
                return restored
            # A confirmed Codex stop needs no old-thread lookup; after a restart
            # that thread may be unloaded, which would block the restart forever.
            if adapter == "codex" and entry["park"]["status"] == "completed":
                return "pending"
            return "completed" if self.original(entry) else "pending"
        if adapter == "agent-mail":
            return mail.observe(run, entry, phase, self.host + "/" + self.sid, self.cwd)
        if adapter == "dashboard" and self.host == "codex":
            return dashboard.observe(run, entry, phase, self.cwd, self.sid)
        raise ValueError("no executable adapter; use host tools and record evidence manually")

    def validate_action(self, entry, phase):
        adapter = entry.get("adapter")
        if adapter in {"process", "codex"}:
            process.restart_spec(entry)  # Never stop a job without its restart recipe.
            process.identity(os.getpid())  # Restart backend is only implemented on Linux.
            if phase == "park" and adapter == "process" and (not hasattr(os, "pidfd_open") or not hasattr(process.signal, "pidfd_send_signal")):
                raise ValueError("pidfd process signalling unavailable")
        if adapter == "dashboard" and self.host != "codex":
            raise ValueError("no Claude dashboard watcher adapter")

    def act(self, entry, phase, directory):
        adapter = entry["adapter"]
        if adapter in {"process", "codex"}:
            if phase == "restore":
                return process.start(entry, directory)
            if adapter == "codex":
                self.codex().stop(entry["resource"], self.timeout)
            else:
                process.stop(entry["resource"], self.timeout)
        elif adapter == "agent-mail":
            mail.act(run, entry, phase, self.host + "/" + self.sid, self.cwd)
        elif adapter == "dashboard":
            dashboard.act(run, entry, phase, self.cwd, self.sid, self.timeout)
        return None


def execute(path, runtime, phase):
    state.require_native(path, runtime.host)
    record = state.read_record(path, state.project(runtime.cwd))
    if path.name != state.CHECKPOINT or not record or record.get("host") != runtime.host:
        raise ValueError("execution requires this project's native host checkpoint")
    if phase == "park" and record["session_id"] != runtime.sid:
        raise ValueError("cannot park another session's resources")
    # Serialize script executors; the journal's revision check also detects host-tool updates.
    with (path.parent / ".runtime.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        record = state.read_record(path, state.project(runtime.cwd))
        state.plan_items(copy.deepcopy(record["items"]))
        for identifier in [entry["id"] for entry in record["items"]]:
            entry = next(i for i in record["items"] if i["id"] == identifier)
            if entry[phase]["status"] in state.TERMINAL:
                continue
            def save(status, evidence, handle=None, target=phase, begin=False):
                nonlocal record, entry
                # Preserve a returned process identity across later uncertain observations.
                handle = handle or (entry[target].get("resource_id") if not begin else None)
                record = state.update(path, target, identifier, status, evidence,
                                      record["revision"], handle, begin=begin)
                entry = next(i for i in record["items"] if i["id"] == identifier)
            began = False
            try:
                validate_resource(entry, runtime.host, record["session_id"])
                observed = runtime.observe(entry, phase)
                if observed in {"completed", "unknown"}:
                    save(observed, "Adapter reconciled current resource state: " + observed)
                    continue
                if phase == "restore" and entry["park"]["status"] != "completed":
                    if runtime.observe(entry, "park") != "completed":
                        raise ValueError("park outcome unresolved; no duplicate resource started")
                    if entry["park"]["status"] in state.TERMINAL:
                        raise ValueError("park outcome was abandoned; manual reconciliation required")
                    save("completed", "Adapter confirmed original resource is settled", target="park")
                runtime.validate_action(entry, phase)
                save("pending", "Adapter confirmed action is still required and safe to retry")
                save("in_progress", "Recovery instructions saved; adapter action begins", begin=True)
                began = True
                handle = runtime.act(entry, phase, path.parent)
                if handle:
                    # Save the returned identity before attempting any additional observation.
                    save("in_progress", "Start returned a live process identity; confirming", handle)
                if runtime.observe(entry, phase) != "completed":
                    raise ValueError("action outcome was not confirmed")
                save("completed", "Adapter confirmed the recorded action outcome", handle)
            except Exception as error:
                # An exception after begin can hide a successful effect. Reconcile next time.
                uncertain = began or entry[phase]["status"] in {"unknown", "in_progress", "failed"}
                save("unknown" if uncertain else "pending", str(error))
        return {"checkpoint": str(path), "phase": phase,
                "complete": all(i[phase]["status"] in state.TERMINAL for i in record["items"]),
                "outcomes": {i["id"]: i[phase]["status"] for i in record["items"]},
                "archived": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["inspect", "plan", "pause", "resume"])
    parser.add_argument("--host", required=True, choices=["codex", "claude"])
    parser.add_argument("--cwd", default=os.getcwd())
    parser.add_argument("--session")
    parser.add_argument("--socket", type=Path)
    parser.add_argument("--dashboard", action="append", default=[])
    parser.add_argument("--keep-role", action="store_true")
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--resources", type=Path, help="additional explicit items and context as JSON")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--state", type=Path)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    sid = state.session_id(args.host, args.session)
    if args.operation in {"inspect", "plan"}:
        plan = inspect(args.host, args.cwd, sid, args.socket or socket_path(), args.dashboard, args.keep_role)
        if args.resources:
            extra = json.loads(args.resources.read_text())
            plan["items"].extend(extra.get("items", []))
            plan["context"] = extra.get("context", "")
        plan = prepare(plan, args.host, args.cwd, sid)
        if args.operation == "plan":
            if args.output is None:
                parser.error("plan requires --output")
            state.atomic_write(args.output, plan)
        print(json.dumps(plan, indent=2))
        return
    if not args.execute:
        parser.error("resource actions require explicit --execute after reviewing the plan")
    path = args.state
    if args.operation == "pause" and path is None:
        if args.plan is None:
            parser.error("pause requires --plan or --state for a partial checkpoint")
        source = json.loads(args.plan.read_text())
        if args.socket and args.host == "codex":
            source["codex_socket"] = str(args.socket.resolve())
        plan = prepare(source, args.host, args.cwd, sid)
        path = state.initialize(args.host, args.cwd, sid, plan)
    elif path is None:
        selected = state.lookup(args.host, args.cwd, sid)
        if not selected["selected"]:
            raise ValueError("no unambiguous checkpoint; inspect park-state select issues")
        path = Path(selected["selected"])
    saved_plan = path.parent / "plan.json"
    recorded_socket = json.loads(saved_plan.read_text()).get("codex_socket") if saved_plan.is_file() else None
    runtime = Runtime(args.host, args.cwd, sid, args.socket or recorded_socket or socket_path())
    try:
        result = execute(path, runtime, "park" if args.operation == "pause" else "restore")
        print(json.dumps(result, indent=2))
    finally:
        runtime.close()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, TimeoutError, subprocess.SubprocessError) as error:
        print("park-runtime: " + str(error), file=sys.stderr)
        sys.exit(1)
