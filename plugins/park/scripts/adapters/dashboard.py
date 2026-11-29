"""Optional dashboard watcher lifecycle; preserves dashboards and open cards."""
import json
import time


def status(run, resource, cwd):
    result = json.loads(run(["agent-dashboard", "codex-watch", "status", "--id", resource["id"],
                             "--thread", resource["thread"]], cwd))
    if not isinstance(result.get("running"), bool):
        raise ValueError("unsupported dashboard watcher status")
    return result


def observe(run, item, phase, cwd, thread):
    resource = dict(item["resource"])
    if phase == "restore":
        if resource["thread"] != thread and status(run, resource, cwd)["running"]:
            raise ValueError("old session watcher is still running; reconcile before rearming")
        # A new/forked session must not arm delivery into the old session.
        resource["thread"] = thread
    result = status(run, resource, cwd)
    if result.get("state") == "delivering":
        raise ValueError("dashboard delivery is in progress; reconcile pending replies")
    if phase == "park":
        return "pending" if result["running"] else "completed"
    if result["running"]:
        return "completed" if result.get("state") == "watching" else "unknown"
    if result.get("state") == "delivered":
        raise ValueError("dashboard already delivered replies; acknowledge them before rearming")
    return "pending"


def act(run, item, phase, cwd, thread, timeout):
    resource = dict(item["resource"])
    if phase == "restore":
        resource["thread"] = thread
    command = ["agent-dashboard", "codex-watch", "stop" if phase == "park" else "start",
               "--id", resource["id"], "--thread", resource["thread"]]
    if phase == "restore":
        command += ["--max", "session"]
    run(command, cwd)
    deadline = time.monotonic() + timeout
    while observe(run, item, phase, cwd, thread) != "completed":
        if time.monotonic() >= deadline:
            raise TimeoutError("dashboard watcher transition was not confirmed")
        time.sleep(0.1)
