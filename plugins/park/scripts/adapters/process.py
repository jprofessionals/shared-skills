"""Explicitly registered Linux processes; never discovers ownership by cwd."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

# Retain Popen handles without waiting for detached jobs; reap finished children
# on subsequent starts. The journal stores the cross-restart identity.
_children = []


def identity(pid):
    if sys.platform != "linux":
        raise ValueError("process identity requires Linux /proc; use host tools elsewhere")
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 1:
        raise ValueError("invalid process PID")
    root = Path("/proc") / str(pid)
    try:
        fields = (root / "stat").read_text().rsplit(")", 1)[1].split()
        if fields[0] == "Z":
            return None
        return {"pid": pid, "start": fields[19],
                "boot": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
                "uid": root.stat().st_uid}
    except FileNotFoundError:
        return None


def present(resource):
    current = identity(resource["pid"])
    return current == resource


def restart_spec(item):
    spec = item.get("restart", {})
    argv = spec.get("argv")
    if not isinstance(argv, list) or not argv or any(not isinstance(x, str) or "\0" in x for x in argv):
        raise ValueError("explicit restart.argv is required before stopping or starting a job")
    cwd = Path(spec["cwd"])
    if not cwd.is_absolute() or not cwd.is_dir():
        raise ValueError("restart.cwd must be an existing absolute directory")
    # Environment values are inherited at execution, never copied into the plan.
    names = spec.get("env_names", [])
    if not isinstance(names, list) or any(not isinstance(n, str) or n not in os.environ for n in names):
        raise ValueError("required restart environment variable is unavailable")
    return argv, cwd


def restored(item):
    outcome = item["restore"]
    if outcome.get("resource_id"):
        resource = json.loads(outcome["resource_id"])
        return "completed" if present(resource) else "pending"
    if outcome["status"] in {"in_progress", "unknown", "failed"}:
        return "unknown"  # A start may have succeeded without its PID being saved.
    return "pending"


def start(item, directory):
    argv, cwd = restart_spec(item)
    identity(os.getpid())  # Refuse unsupported hosts before creating a process.
    log = directory / (item["id"] + ".log")
    fd = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "ab") as output:
        child = subprocess.Popen(argv, cwd=cwd, stdin=subprocess.DEVNULL,
                                 stdout=output, stderr=output,
                                 start_new_session=True, close_fds=True)
    _children[:] = [c for c in _children if c.poll() is None]
    _children.append(child)
    resource = identity(child.pid)
    if resource is None or child.poll() is not None:
        raise ValueError("job exited before a live process identity could be confirmed")
    return json.dumps(resource, sort_keys=True)


def stop(resource, timeout):
    if resource.get("uid") != os.getuid():
        raise ValueError("process belongs to another user")
    if not hasattr(os, "pidfd_open") or not hasattr(signal, "pidfd_send_signal"):
        raise ValueError("race-safe process signalling is unavailable; use host tools")
    fd = os.pidfd_open(resource["pid"])
    try:
        if not present(resource):
            raise ValueError("process identity changed before signalling")
        signal.pidfd_send_signal(fd, signal.SIGTERM)
        deadline = time.monotonic() + timeout
        while present(resource):
            if time.monotonic() >= deadline:
                raise TimeoutError("process exit was not confirmed")
            time.sleep(0.05)
    finally:
        os.close(fd)
