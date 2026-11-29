# Optional code adapters and recovery plans

`../../../scripts/park-runtime.py` provides explicit inspection, planning and
execution without a model turn. It is never invoked by a hook. Use an absolute
script path and `python3 -I -B`. Running it does not require installing Park
into an agent. Review recorded commands and current authority before execution.

## Interfaces and scope

| Adapter | Discovery and actions | Requirements and limits |
| --- | --- | --- |
| `codex` | Lists the current loaded thread's background terminal handles, item IDs, command text and cwd; terminates one recorded handle and confirms absence. | Existing Codex App Server Unix WebSocket, experimental API support, optional Python `websockets (tested: 16.0)`. No server/thread/turn is started. An unloaded thread or unavailable API leaves inventory unknown. |
| `process` | Captures an explicitly registered PID's Linux boot/start-time/UID identity; SIGTERM through a pidfd, confirmed exit; starts recorded argv without a shell. | Linux `/proc` and pidfd signalling. Explicit `owned: true`; no ownership inference from cwd. Stops one process, not its child tree or arbitrary system services. |
| `agent-mail` | Read-only `context --json`, release/acquire of roles owned by this native session identity, owner verification. | Installed `agent-mail` CLI with context schema 1. No messages, takeover commands, role creation or installation. Missing tools/conflicting owners keep recorded items unresolved. |
| `dashboard` | Inspects an explicitly named Codex reply watcher; requests stop and confirms it; rearms for the current session, confirms watching. | Installed `agent-dashboard codex-watch` CLI. Does not create/archive dashboards or alter cards. Delivering/delivered replies need reconciliation. Status may create CLI lock/state directories. Claude watcher lifecycle is not implemented. |
| `manual` | Preserves work for exposed host tools and the checkpoint helper. | No script adapter for subagent enumeration, messaging, shutdown or restoration. No automatic execution of arbitrary saved commands. |

Codex inventory uses the documented experimental
[App Server background-terminal API](https://learn.chatgpt.com/docs/app-server).
Discovery is scoped to that loaded thread; it is not an inventory of every
machine process, child agent, scheduler or external service. No equivalent
Claude terminal API has been verified here. Missing inventory is unknown,
not an empty list. Last known resources can be added to the plan manually.

Only the Codex socket adapter needs `websockets`; all other code uses Python's
standard library. Install that optional dependency in your chosen Python
environment if needed; Park never installs it. The socket defaults to
`<CODEX_HOME>/app-server-control/app-server-control.sock`; `--socket` can name
an existing socket. Neither connection nor planning starts a model turn. Code job pause/resume
requires the Linux restart backend; inspection can run on other POSIX hosts.
A custom socket is retained in the plan and recovery commands.

## Inspect and prepare

Substitute actual values. Inspection/planning performs no lifecycle actions;
optional CLI inspection can access its own registry. Omit `--dashboard` when
unused. An already inactive watcher is not scheduled to start on resume.

```text
python3 -I -B <runtime> inspect --host codex --cwd <repo> --session <UUID>
python3 -I -B <runtime> plan --host codex --cwd <repo> --session <UUID> --dashboard <existing-id> --resources <resources.json> --output <plan.json>
```

`--resources` is optional. It adds explicit items and task context. For a
session-owned Linux worker not discoverable through a host terminal API:

```json
{
  "context": "Task, branch/HEAD/status, reason, next steps and blockers",
  "items": [
    {
      "id": "job:watcher",
      "kind": "job",
      "adapter": "process",
      "owned": true,
      "resource": {"pid": 12345},
      "restart": {
        "argv": ["npm", "run", "watch"],
        "cwd": "/absolute/project",
        "env_names": ["REQUIRED_VARIABLE"]
      },
      "park_action": "Stop this owned worker and confirm exit",
      "restore_action": "Reconcile original/returned identity; start argv if confirmed absent"
    }
  ]
}
```

The planner replaces that PID with boot/start-time/UID identity. Do not list
the same worker both as a Codex terminal and a registered process. Inspect
`plan.json` before executing: schema, canonical repo, host, session, limitations,
resources and actions. Add `restart.argv` and an absolute `restart.cwd` to each
job; Codex's observed command string is historical data and is **never parsed
or evaluated as shell code**. Environment values are inherited at execution;
only required names are recorded. Keep secrets out of arguments and context.

Plans include exact `recovery_commands` for continuing pause and resuming the
native checkpoint. On a new session supply its actual `--session` instead;
mail acquisition and watcher delivery target the current native identity.
The same project resolver and journal are used by the skill, script and hook.

Automatic inventory includes manual items for agent/terminal/role inventory
that could not be established. Resolve those with the exposed host tools and
record evidence using `park-state.py`. Keep actual agent notes/actions as
individual items. Do not remove unresolved work to make a summary look complete.
`--keep-role` excludes release/reacquisition and records retention in limitations.

## Execute and reconcile

```text
python3 -I -B <runtime> pause --host codex --cwd <repo> --session <UUID> --plan <plan.json> --execute
python3 -I -B <runtime> pause --host codex --cwd <repo> --session <UUID> --state <checkpoint.json> --execute
python3 -I -B <runtime> resume --host codex --cwd <repo> --session <UUID> --state <checkpoint.json> --execute
```

The first pause binds the plan to this project/host/session, persists an
unchanged `plan.json` next to the new ledger, then reads back `checkpoint.json`
before acting. Existing parks are never overwritten. Subsequent pause retries
use `--state`; resume without it uses validated project lookup. Legacy Markdown
still requires the skill's native adoption/notes reconciliation first.

Each item is reconciled, validated, marked `in_progress` durably, acted on and
confirmed. Missing restart recipes prevent job stops. Missing capabilities
leave independent items executable and affected work pending/unknown. CLI
errors are recorded without copying arbitrary CLI output. A runner lock and
journal revision checks prevent concurrent script executors from starting the
same item; other external actors must still honor the journal protocol.

A returned job identity is saved before further checks. A lost start reply
with no identity stays unknown and is **not blindly retried**. An old dead
identity does not establish that a later uncertain start failed. Confirmed
role ownership and watcher state can reconcile their uncertain effects. An
unloaded Codex thread cannot prove an original job absent. If the original
resource is still running, resume can confirm its reuse without claiming the
park stop succeeded. Completed/abandoned items are skipped on repeated resume.

Process restoration confirms a live process, not application readiness or
restored in-memory state. It starts detached with stdin closed and stdout/stderr
appended to a private item log beside the checkpoint. Terminals, interactive
stdin, process trees and memory cannot be reconstructed from a PID. Required
environment values must still be available. New jobs are local processes, not
new Codex terminal handles. The adapters cannot provide exactly-once effects. Agent Mail context and
acquisition are separate CLI calls: the inspected CLI can reap a dead owner
inside acquisition. Observed other owners block the adapter, but a concurrent
ownership change cannot be excluded atomically through this CLI. Reconcile
ownership before retrying; Park does not modify the external CLI or spool.

The script reports `complete`, per-item outcomes and `archived: false`; it
**never automatically archives**. Resolve manual/uncertain items with evidence,
then use the [checkpoint helper](checkpoints.md#archive) after every required
restore is confirmed, or the user explicitly abandons specific remaining work.
Saved plans are recovery instructions, not a grant of future authority.
