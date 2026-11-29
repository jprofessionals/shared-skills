# Checkpoint contract

The bundled helper is `../../../scripts/park-state.py` relative to this file
(`../../scripts/park-state.py` relative to `SKILL.md`). Invoke it with
`python3 -I`, an absolute script path, `--host codex|claude`, and an absolute
`--cwd`. The helper runs no saved command and invokes no agent/integration.

## Create before acting

Prepare a JSON plan on stdin. Example item; substitute observed values:

```json
{
  "context": "Reason, task, branch/HEAD/status, blockers, and next steps",
  "capabilities": {"enumeration": "actual tool", "shutdown": "unavailable"},
  "limitations": ["Cannot confirm agent shutdown on this host"],
  "items": [
    {
      "id": "job:watcher",
      "kind": "job",
      "park_action": "Stop only the identified session-owned terminal and confirm exit",
      "restore_action": "Reconcile its identity; if absent, run the recorded command in cwd",
      "command": ["npm", "run", "watch"],
      "cwd": "/absolute/project",
      "resource": {"terminal_id": "observed-id", "process_start": "observed-start-identity"}
    }
  ]
}
```

Kinds: `job`, `agent`, `role`, `integration`, `command`. IDs must be unique
simple names. Add observed metadata freely: brief/note path, worktree, last
known state, role name, exact recovery command and non-secret environment.
Retained roles and read-only observations can live in context; actions needed
on resume must be items. No required action may be omitted to permit archive.

```text
python3 -I <helper> path --host <host> --cwd <repo>
python3 -I <helper> init --host <host> --cwd <repo> < plan.json
```

`init` prints the checkpoint path. It refuses to overwrite active state.
It also writes the unchanged input as `plan.json` beside the ledger before
creating the checkpoint. The plan is the recovery recipe; `checkpoint.json`
is the authoritative progress record. Read the resulting JSON before effects.
It contains `schema: 1`, canonical
`repo`, physical `cwd`, original `session_id`, `host`, `parked_at`, revision,
context, capabilities, limitations and items. Each item has independent `park`
and `restore` objects containing `status`, `evidence`, and, after updates,
`at` and an optional `resource_id`. All new outcomes start `pending`.
Updates retain previous outcomes in the item's `history`, including earlier
agent note text and resource handles. Read this history during reconciliation;
changing an unknown outcome must not discard its saved checkpoint note.

An item's park outcome can be completed by observation when its park action
needed no effect, e.g. recording an initial resume command. Completed means
the **specified action** is confirmed; never use it to conceal an unconfirmed
shutdown or missing capability. Preserve agent checkpoint text in evidence
before any shutdown. If saving a separate note, save it durably first and
record its path; an agent reply alone is not a durable checkpoint.

## Select and adopt

```text
python3 -I <helper> select --host <host> --cwd <repo>
python3 -I <helper> adopt --host <host> --cwd <repo> --state <legacy-manifest.md> < plan.json
```

`select` returns `selected`, `record`, `repo`, and `issues` (paths/reasons).
It is read-only. Native config is searched before Codex's custom/default
Claude roots; Claude reads only its own config. Legacy slug candidates derive
from the invocation cwd, its physical path, and the canonical project root.
Every candidate must contain a valid, unique absolute Repo and a timezone
timestamp. Repo resolves by the same project normalization. Invalid records
remain intact. A malformed `checkpoint.json` is reported, never bypassed in
favor of the older `manifest.md` beside it.

`adopt` creates a native `park/legacy-<sha256>/checkpoint.json`. Its key hashes
the absolute original manifest path, a NUL separator, and its exact bytes.
It retains the original session key, parked timestamp, `legacy_manifest` path
and `legacy_text`. No legacy file is rewritten or moved, and Codex never writes
its new ledger in Claude directories. Every adopted outcome starts `unknown`:
the legacy format has no durable per-action restoration history. Reconcile
and record observations before any retry. Relative notes resolve from the
**original legacy manifest directory**, not the new ledger directory. Absolute
paths remain unchanged. No manual migration is required. Selection and the
hook match an active adopted ledger by its original `session_id`.

## Record an attempt and its result

Read the latest revision before every update. Shell arguments below are
placeholders; quote paths and evidence as ordinary data.

```text
python3 -I <helper> begin --host <host> --cwd <repo> --state <checkpoint.json> --revision <N> --phase park --item job:watcher --evidence "identified owned terminal; stop next"
python3 -I <helper> record --host <host> --cwd <repo> --state <checkpoint.json> --revision <N+1> --phase park --item job:watcher --status completed --evidence "exact terminal exit observed"
```

Use `--phase restore` for restoration. `begin` durably writes `in_progress`;
only after it succeeds may the corresponding effect start. `record` requires
nonempty evidence and supports `pending`, `unknown`, `completed`, `failed`,
`abandoned`, plus `--resource-id <confirmed-handle>`. Include full observations
needed by the next session, not just "done". `failed` means a reported failure;
it can still need reconciliation for partial effects.

`begin` refuses completed/abandoned/uncertain/failed outcomes. Reconcile the
latter with live evidence and record `completed`, or `pending` only after
confirming another attempt is safe. If reconciliation is unavailable, record
`unknown` or leave `in_progress`. A restore attempt also requires a confirmed
park outcome; reconcile that outcome first. An existing live resource can
itself satisfy restoration, with evidence, without another start operation.
Completed/abandoned outcomes cannot be changed. Failed/unavailable independent
items do not prevent work on other items.

Updates hold a directory lock and check revision, then write a private
temporary file, fsync it, atomically replace the checkpoint, and fsync the
directory. Interruption before replacement preserves the previous file;
after replacement it leaves the new file. If a command's result is lost,
reread the file before proceeding. Use a local filesystem supporting POSIX
locks/atomic rename. This journal cannot atomically commit a host tool action.

## Archive

```text
python3 -I <helper> archive --host <host> --cwd <repo> --state <checkpoint.json> --revision <N>
```

Requires every restore outcome `completed` or explicitly user-authorized
`abandoned`. Moves the entire session directory by rename into
`<park-root>/archive/<session-id>-<unique-suffix>/`. For adopted records the
target is instead `archive/legacy-<sha256>/`: a native receipt for that exact
legacy manifest path/content. Original legacy files remain untouched; lookup
skips them only when this receipt confirms every restore outcome is resolved.
A changed legacy manifest is a new candidate requiring reconciliation. Archives
are otherwise excluded from lookup. If interrupted,
inspect active/archive paths before trying again. The archive suffix names
a storage directory; it is never a session name or CLI resume target.
