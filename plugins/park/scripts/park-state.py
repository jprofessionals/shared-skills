#!/usr/bin/env python3
"""Park's local identity, selection and checkpoint helper. Never runs actions."""
import argparse
import copy
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import uuid

CHECKPOINT = "checkpoint.json"
TERMINAL = {"completed", "abandoned"}
STATUSES = {"pending", "in_progress", "unknown", "completed", "failed", "abandoned"}


def now():
    return datetime.now(timezone.utc).isoformat()


def project(cwd):
    """Physical worktree root; non-Git projects use their physical cwd."""
    path = Path(cwd).resolve(strict=True)
    if not path.is_dir():
        raise ValueError("project path must be a directory")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        result = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, env=env, timeout=5, check=False)
        if result.returncode == 0:
            path = Path(result.stdout.rstrip("\n")).resolve(strict=True)
    except FileNotFoundError:
        pass  # No Git: cannot safely equate a subdirectory with its worktree.
    return str(path)


def key(repo):
    return "park-v2-" + hashlib.sha256(os.fsencode(repo)).hexdigest()


def session_id(host, supplied=None):
    value = supplied if supplied is not None else os.environ.get(
        "CODEX_THREAD_ID" if host == "codex" else "CLAUDE_CODE_SESSION_ID", "latest")
    value = value or "latest"
    if value in {".", "..", "archive"} or not re.fullmatch(r"[A-Za-z0-9._-]+", value):
        raise ValueError("invalid session id")
    return value


def config(host):
    return Path(os.environ.get("CODEX_HOME" if host == "codex" else "CLAUDE_CONFIG_DIR")
                or Path.home() / (".codex" if host == "codex" else ".claude")).resolve()


def destination(host, cwd, sid):
    return config(host) / "projects" / key(project(cwd)) / "park" / sid


def require_native(path, host):
    try:
        path.resolve().relative_to(config(host))
    except ValueError:
        raise ValueError("checkpoint writes must stay in the native host config") from None


def legacy_key(path):
    # A receipt applies only to this exact legacy file and its saved contents.
    content = os.fsencode(str(path.resolve())) + b"\0" + path.read_bytes()
    return "legacy-" + hashlib.sha256(content).hexdigest()


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("Parked at must be a timestamp string")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Parked at needs a timezone")
    return parsed.timestamp()


def read_record(path, repo):
    if path.name == CHECKPOINT:
        record = json.loads(path.read_text())
        if not isinstance(record, dict) or record.get("schema") != 1:
            raise ValueError("unknown checkpoint schema")
        if not isinstance(record.get("revision"), int) or record["revision"] < 0:
            raise ValueError("invalid checkpoint revision")
        if not isinstance(record.get("items"), list):
            raise ValueError("invalid checkpoint items")
        seen = set()
        for item in record["items"]:
            if not isinstance(item, dict) or not isinstance(item.get("id"), str) or item["id"] in seen:
                raise ValueError("invalid or duplicate checkpoint item")
            seen.add(item["id"])
            for phase in ("park", "restore"):
                outcome = item.get(phase)
                if not isinstance(outcome, dict) or outcome.get("status") not in STATUSES:
                    raise ValueError("invalid checkpoint outcome")
                if not isinstance(outcome.get("evidence"), str):
                    raise ValueError("invalid checkpoint evidence")
        recorded_repo, parked_at = record.get("repo"), record.get("parked_at")
    else:
        text = path.read_text()
        def field(name):
            matches = re.findall(r"^- \*\*" + name + r":\*\*[ \t]*(.+)$", text, re.M)
            if len(matches) != 1:
                raise ValueError("missing or ambiguous " + name)
            return matches[0].strip()
        recorded_repo, parked_at = field("Repo"), field("Parked at")
        record = {"repo": recorded_repo, "parked_at": parked_at, "legacy": True}
    if not isinstance(recorded_repo, str) or not Path(recorded_repo).is_absolute():
        raise ValueError("Repo must be an absolute directory")
    if project(recorded_repo) != repo:
        return None
    timestamp(parked_at)
    return record


def lookup(host, cwd, sid, exact=False):
    repo = project(cwd)
    configs = [config(host)]
    if host == "codex":
        configs += [config("claude"), (Path.home() / ".claude").resolve()]
    configs = list(dict.fromkeys(configs))
    slugs = list(dict.fromkeys(str(p).replace("/", "-") for p in
                              [Path(cwd).absolute(), Path(cwd).resolve(), Path(repo)]))
    roots = [((order, name != key(repo)), base / "projects" / name / "park")
             for order, base in enumerate(configs) for name in [key(repo), *slugs]]
    candidates, issues = [], []
    for rank, root in roots:
        for directory in sorted(root.glob("*")):
            if directory.name == "archive":
                continue
            if exact and directory.name != sid and not directory.name.startswith("legacy-"):
                continue
            path = directory / CHECKPOINT
            if not path.is_file():
                path = directory / "manifest.md"
            if not path.is_file():
                continue
            try:
                record = read_record(path, repo)
                if record is None:
                    issues.append({"path": str(path), "reason": "Repo belongs to another project"})
                else:
                    if not record.get("legacy"):
                        require_native(path, host)
                        if record.get("host") != host:
                            raise ValueError("checkpoint belongs to another host")
                    if record.get("legacy"):
                        identity = legacy_key(path)
                        receipt = destination(host, cwd, identity).parent / "archive" / identity / CHECKPOINT
                        if receipt.is_file():
                            resolved = read_record(receipt, repo)
                            if (resolved and resolved.get("host") == host
                                    and resolved.get("legacy_manifest") == str(path.resolve())
                                    and all(i["restore"]["status"] in TERMINAL for i in resolved["items"])):
                                continue
                    if exact and record.get("session_id", directory.name) != sid:
                        continue
                    candidates.append((rank, path, record))
            except (ValueError, OSError, TypeError, KeyError) as error:
                issues.append({"path": str(path), "reason": str(error)})
    matches = [c for c in candidates if c[2].get("session_id", c[1].parent.name) == sid]
    if matches:
        rank = min(c[0] for c in matches)
        matches = [c for c in matches if c[0] == rank]
        chosen = matches[0] if len(matches) == 1 else None
        if chosen is None:
            issues += [{"path": str(c[1]), "reason": "ambiguous exact-session records"} for c in matches]
    elif exact or not candidates:
        chosen = None
    else:
        newest = max(timestamp(c[2]["parked_at"]) for c in candidates)
        matches = [c for c in candidates if timestamp(c[2]["parked_at"]) == newest]
        rank = min(c[0] for c in matches)
        matches = [c for c in matches if c[0] == rank]
        chosen = matches[0] if len(matches) == 1 else None
        if chosen is None:
            issues += [{"path": str(c[1]), "reason": "ambiguous newest Parked at"} for c in matches]
    return {"repo": repo, "selected": str(chosen[1]) if chosen else None,
            "issues": issues, "record": chosen[2] if chosen else None}


def sync_directory(directory):
    fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic_write(path, value):
    """A failed/interrupted replacement leaves the previous checkpoint usable."""
    fd, temporary = tempfile.mkstemp(prefix=".checkpoint-", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(value, stream, ensure_ascii=True, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        sync_directory(path.parent)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


@contextmanager
def locked(directory):
    fd = os.open(directory, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def plan_items(items):
    if not isinstance(items, list):
        raise ValueError("items must be a list")
    seen = set()
    for item in items:
        identifier = item["id"]
        if not re.fullmatch(r"[A-Za-z0-9_.:-]+", identifier) or identifier in seen:
            raise ValueError("item ids must be unique simple names")
        seen.add(identifier)
        if item["kind"] not in {"job", "agent", "role", "integration", "command"}:
            raise ValueError("unknown item kind")
        for phase in ("park", "restore"):
            if not item.get(phase + "_action"):
                raise ValueError("each item needs park_action and restore_action")
            item[phase] = {"status": "pending", "evidence": "not attempted"}
    return items


def initialize(host, cwd, sid, plan, legacy=None):
    repo = project(cwd)
    if legacy and (legacy.name != "manifest.md" or read_record(legacy, repo) is None):
        raise ValueError("legacy manifest must belong to this project")
    directory = destination(host, cwd, legacy_key(legacy) if legacy else sid)
    require_native(directory, host)
    if legacy and (directory.parent / "archive" / directory.name).exists():
        raise ValueError("legacy record already resolved; inspect its native archive")
    directory.mkdir(parents=True, exist_ok=True)
    sync_directory(directory.parent)
    with locked(directory):
        path = directory / CHECKPOINT
        if path.exists() or (not legacy and (directory / "manifest.md").exists()):
            raise ValueError("existing park must be resumed; refusing to overwrite it")
        snapshot = copy.deepcopy(plan)
        record = {"schema": 1, "repo": repo, "cwd": str(Path(cwd).resolve()),
                  "session_id": legacy.parent.name if legacy else sid,
                  "host": host, "parked_at": now(), "revision": 0,
                  "context": plan.get("context", ""),
                  "capabilities": plan.get("capabilities", {}),
                  "limitations": plan.get("limitations", []),
                  "items": plan_items(copy.deepcopy(plan["items"]))}
        if legacy:
            record["parked_at"] = read_record(legacy, repo)["parked_at"]
            record["legacy_manifest"] = str(legacy.resolve())
            record["legacy_text"] = legacy.read_text()
            for item in record["items"]:
                for phase in ("park", "restore"):
                    item[phase] = {"status": "unknown", "evidence": "legacy record has no action ledger; reconcile before acting"}
        # Immutable recovery instructions precede the mutable action ledger.
        # No effects are allowed until the checkpoint has also been read back.
        atomic_write(directory / "plan.json", snapshot)
        atomic_write(path, record)
    return path


def update(path, phase, identifier, status, evidence, revision, resource_id=None, begin=False):
    with locked(path.parent):
        record = json.loads(path.read_text())
        if record["revision"] != revision:
            raise ValueError("checkpoint changed; reread before continuing")
        item = next(i for i in record["items"] if i["id"] == identifier)
        previous = item[phase]["status"]
        if begin:
            if previous in TERMINAL or previous in {"in_progress", "unknown", "failed"}:
                raise ValueError("do not repeat completed or uncertain actions; reconcile evidence")
            if phase == "restore" and item["park"]["status"] != "completed":
                raise ValueError("parking outcome unresolved; reconcile before restoration")
        elif previous in TERMINAL:
            raise ValueError("confirmed outcomes are immutable")
        if not evidence.strip():
            raise ValueError("record observation or reconciliation evidence")
        outcome = {"status": status, "evidence": evidence, "at": now()}
        if resource_id:
            outcome["resource_id"] = resource_id
        item.setdefault("history", []).append({"phase": phase, **item[phase]})
        item[phase] = outcome
        record["revision"] += 1
        atomic_write(path, record)
        return record


def archive(path, revision):
    with locked(path.parent):
        record = json.loads(path.read_text())
        if record["revision"] != revision:
            raise ValueError("checkpoint changed; reread before archiving")
        if any(i["restore"]["status"] not in TERMINAL for i in record["items"]):
            raise ValueError("unresolved restoration; keep this checkpoint active")
        directory = path.parent
        archives = directory.parent / "archive"
        require_native(archives, record["host"])
        archives.mkdir(exist_ok=True)
        target = archives / (directory.name if record.get("legacy_manifest")
                             else directory.name + "-" + uuid.uuid4().hex)
        os.rename(directory, target)
        sync_directory(archives)
        sync_directory(directory.parent)
        return target


def reminder(host, payload):
    sid, cwd = payload.get("session_id"), payload.get("cwd") or os.getcwd()
    if not isinstance(sid, str) or not sid:
        return ""
    result = lookup(host, cwd, session_id(host, sid), exact=True)
    command = "$park resume" if host == "codex" else "/park resume"
    if result["selected"]:
        record = result["record"]
        partial = not record.get("legacy") and any(
            item["park"]["status"] != "completed" for item in record["items"])
        heading = "# This session has a partial Park checkpoint" if partial else "# This session was parked"
        issues = (f"{len(result['issues'])} other record(s) failed project validation; left intact.\n"
                  if result["issues"] else "")
        return (f"{heading}\n\n"
                f"Recorded at {record['parked_at']}. Manifest: {result['selected']}\n\n"
                f"{issues}"
                f"Tell the user they can run `{command}` to restore this session.\n"
                "Do not restore or archive anything until they explicitly invoke Park resume.\n")
    if result["issues"]:
        return ("# Park records need attention\n\n"
                f"Project identity could not validate {len(result['issues'])} record(s). "
                f"They were left intact. Run `{command}` to inspect lookup issues; "
                "do not restore or archive automatically.\n")
    return ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["path", "select", "init", "adopt", "begin", "record", "archive", "remind"])
    parser.add_argument("--host", choices=["codex", "claude"], required=True)
    parser.add_argument("--cwd", default=os.getcwd())
    parser.add_argument("--session")
    parser.add_argument("--state", type=Path, help="checkpoint.json (manifest.md for adopt)")
    parser.add_argument("--phase", choices=["park", "restore"])
    parser.add_argument("--item")
    parser.add_argument("--status", choices=sorted(STATUSES - {"in_progress"}))
    parser.add_argument("--evidence", default="")
    parser.add_argument("--resource-id")
    parser.add_argument("--revision", type=int)
    args = parser.parse_args()
    if args.operation == "remind":
        try:
            print(reminder(args.host, json.load(sys.stdin)), end="")
        except (ValueError, OSError, TypeError, AttributeError, subprocess.TimeoutExpired):
            pass  # Hook errors never prevent session start.
        return
    sid = session_id(args.host, args.session)
    if args.operation == "path":
        print(destination(args.host, args.cwd, sid))
    elif args.operation == "select":
        print(json.dumps(lookup(args.host, args.cwd, sid), indent=2))
    elif args.operation in {"init", "adopt"}:
        if args.operation == "adopt" and args.state is None:
            parser.error("adopt needs --state manifest.md")
        print(initialize(args.host, args.cwd, sid, json.load(sys.stdin),
                         args.state if args.operation == "adopt" else None))
    else:
        if args.state is None or args.revision is None:
            parser.error("mutation needs --state and --revision")
        require_native(args.state, args.host)
        record = read_record(args.state, project(args.cwd))
        if record is None:
            raise ValueError("checkpoint belongs to another project")
        if args.state.name != CHECKPOINT or record.get("host") != args.host:
            raise ValueError("mutation needs this host's native checkpoint.json")
        if args.operation == "archive":
            print(archive(args.state, args.revision))
        else:
            if not args.phase or not args.item or (args.operation == "record" and not args.status):
                parser.error("transition needs --phase, --item and a record --status")
            print(json.dumps(update(args.state, args.phase, args.item,
                                    "in_progress" if args.operation == "begin" else args.status,
                                    args.evidence, args.revision, args.resource_id,
                                    begin=args.operation == "begin"), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, TypeError, KeyError, StopIteration, subprocess.TimeoutExpired) as error:
        print("park-state: " + str(error), file=sys.stderr)
        sys.exit(1)
