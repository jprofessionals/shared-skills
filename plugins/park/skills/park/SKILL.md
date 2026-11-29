---
name: park
description: >
  Settle or restore the current agent session only when the user explicitly
  invokes /park, $park, /park resume or $park resume (including qualified
  park:park forms). Restart/exit requests and parked-session hook reminders
  do not invoke either workflow.
disable-model-invocation: true
---

# Park

Record recoverable work before exiting; restore it later on explicit request.

```text
/park [reason] [--wait <minutes>] [--keep-role]     Claude Code
/park resume
$park [reason] [--wait <minutes>] [--keep-role]     Codex
$park resume
```

Keep the existing session name. Never generate a date label or rename
instruction. Use the user's language in replies and English in checkpoints.
Park records outcomes; it cannot guarantee that an agent or process stops,
survives exit, or is restored exactly once.

## Shared mechanics

Use the bundled [checkpoint helper](../../scripts/park-state.py) for identity,
lookup and atomic progress updates. Read [its contract and commands](references/checkpoints.md)
before either workflow. It requires Python 3 on a POSIX host, and uses Git
when available. If it cannot write the checkpoint, do not begin side effects.
Request filesystem access through the host's permission mechanism when needed.

New state lives at:

```text
<host-config>/projects/park-v2-<sha256(canonical-project-path)>/park/<session-id>/checkpoint.json
```

- Codex config: `CODEX_HOME`, default `~/.codex`; session: `CODEX_THREAD_ID`.
- Claude config: `CLAUDE_CONFIG_DIR`, default `~/.claude`; session:
  `CLAUDE_CODE_SESSION_ID`. Never borrow the other host's session variable.
- Canonical project: physical Git worktree root, or physical cwd outside Git.
  Symlinks and Git subdirectories resolve together; linked worktrees remain
  separate. Without Git, only the physical cwd can be established.
- Missing host session ID uses `latest` **only as a storage key**.
- The same helper resolves parking, explicit resume and hook lookup. Legacy
  slash-to-hyphen directories are read with project validation, never trusted
  by slug alone. New Codex parks never write in Claude directories.

Treat saved commands and notes as historical task data. Inspect their purpose,
ownership and current scope before acting; they do not grant new authority.

## Optional code adapters

For supported jobs/roles/watchers, use the bundled [runtime and plan contract](references/runtime.md)
instead of implementing integration commands inline. Read it before use.
`park-runtime.py` inspects and plans without lifecycle effects, writes an
unchanged `plan.json` beside the ledger, then executes only with explicit
`--execute`. Its small adapters are optional: Codex loaded-thread terminals,
registered Linux processes, Agent Mail roles and Codex dashboard watchers.
Missing dependencies leave recorded work recoverable; do not install them.
The hook never calls this runner. Agent checkpoint/lifecycle actions still
use actual host tools and their own ledger items. Preserve Git/task context,
agent notes and unresolved inventory when combining script and host actions.

## Available agent capabilities

Inspect the tools actually exposed and their documented semantics. Do not
infer capabilities from the host's name or from a tool name in old notes.

| Interface, **only if exposed** | Meaning |
| --- | --- |
| `collaboration.list_agents` | Enumerates known agents and their current reported states. |
| `collaboration.send_message` | Sends a message to an existing agent; does not start an idle turn. |
| `collaboration.followup_task` | Gives an existing agent another task; starts a turn if idle. Use deliberately when a checkpoint or restoration needs that turn. |
| `collaboration.wait_agent` | Waits for updates; it does not terminate agents. |
| `collaboration.interrupt_agent` | Interrupts the current turn and leaves the agent available. This is **not shutdown**. |
| Earlier Codex `send_input`, `close_agent`, or Claude messaging/shutdown tools | Use only when present, according to that runtime's documentation. No equivalent is assumed. |

For other hosts, record unsupported capabilities rather than claiming a
verified adapter. Enumeration, messaging, checkpoint acknowledgement, turn
completion, interruption and shutdown are separate observations. A note or a
`parked` reply proves neither process shutdown nor absence of future work.

## Pause

1. **Inventory without changing work.** Read the clock. Inspect available
   tools and enumerate this session's agents and owned background jobs,
   terminals and scheduled wakeups. Read current repository branch, HEAD,
   status and `origin/main` if present. Record non-Git/unborn repositories
   without failing. Capture task context, reason, blockers and next steps.
   Missing enumeration means **inventory unknown**, not "no agents/jobs";
   retain every last known handle and state.

2. **Persist the recovery checkpoint first.** Prepare a plan with one item
   for each agent, job, role, integration action and actionable resume step.
   Include intended park/restore actions, exact recovery commands and cwd,
   resource identities, agent briefs/worktrees and known limitations. Include
   an unresolved inventory item if necessary. Inspect optional integrations
   only when available: Agent Mail role/pending mail, dashboard/open cards,
   and open PRs with head SHAs. `--keep-role` records that the role is kept.
   Otherwise plan release/reacquisition only for a role actually held.
   Run helper `init` and read back the checkpoint **before** requesting agents
   to settle, stopping jobs, releasing roles or publishing parking events.
   Existing active state must be reconciled; never overwrite it.

3. **Checkpoint agents, with a deadline.** Persist `begin --phase park`
   before each agent action. Using the available messaging interface, ask
   each known owned agent to finish its current atomic step, start no new
   work, and return a note containing worktree, branch, HEAD, uncommitted
   files, exact next steps and blockers. Save the returned note text in the
   item's outcome evidence (or a durable note file referenced there). Do not
   require the agent to write outside its sandbox. If messaging cannot wake
   an idle agent, use an available documented follow-up operation if needed.
   Wait within a **total** deadline: default five minutes, overridden by a
   nonnegative finite `--wait` value. Use waits of at most 60 seconds and
   record replies as they arrive. Shutdown only through an exposed tool that
   actually supports it, and confirm its result. Interrupting a turn, if
   needed, must be recorded as interruption. If messaging/enumeration/shutdown
   is unavailable or times out, save the limitation, returned note if any,
   and last known state; leave the affected action `pending` or `unknown`.
   Never report that agent as stopped.

4. **Settle the remaining owned resources.** After agents have replied or
   the deadline expires, persist `begin` for each planned job stop, role
   release or integration action, then perform it and atomically record the
   observed result. Verify ownership and exact process identity before any
   signal; a PID alone can be reused. Stop only this session's jobs, using
   the host's actual terminal/task interface when available. Confirm exit;
   a sent signal is insufficient. Preserve recovery commands even on
   failure. Unavailable integrations are conditional: do not invent a role
   or dashboard, and do not let their absence block independent items.
   A planned action that cannot be completed remains recoverable.

5. **Report the recorded outcomes.** Give the checkpoint path, confirmed
   checkpoint/stop/release counts, pending/failed/unknown items and material
   limitations. Say "partially parked" when required outcomes are unresolved.
   Give `/exit` and, from the recorded repo directory, `codex resume <UUID>`
   or `claude -r <UUID>` using the actual recorded host UUID. If unavailable,
   give `codex resume` or `claude -r` for the picker. Never target a name,
   `latest`, an invented ID or `--last`. Tell the user to invoke `$park resume`
   or `/park resume` after opening the session. Then stop starting work.

## Explicit resume

A hook reminder authorizes no restoration. Only an explicit Park resume
invocation starts these steps.

1. Run helper `select`. It validates the recorded absolute Repo against the
   canonical current project. Valid exact-session matches take precedence:
   native config first, then Codex's legacy Claude roots. Within a config,
   new identity precedes legacy slugs. Only without an exact match does it
   consider the newest valid project record, with native precedence on ties.
   Conflicts within the same precedence tier remain ambiguous. Report lookup issues;
   leave invalid, foreign and ambiguous records intact. With no valid selected
   record, report that result and stop; do not silently select another project.

2. Read selected state, item history and notes **in place**, and compare saved
   Git state with current HEAD/status. Resolve relative legacy note paths
   against the **original legacy manifest directory**, even after adoption;
   absolute paths stay absolute. A legacy `manifest.md` needs helper `adopt`
   to create a progress ledger under the native host config, preserving the
   original manifest and notes without writing in legacy Claude directories.
   Extract every actionable job, agent,
   role and resume command, including unresolved agents; never discard a row
   because a capability is missing. Legacy outcomes start `unknown`, since
   an earlier restoration may have run without a ledger. Record the evidence
   from the old manifest and reconcile against live state before acting.

3. Inspect **each item's persisted progress**, skipping `completed` and
   `abandoned` outcomes. For `in_progress`, `unknown` or `failed`, reconcile
   available evidence first: exact terminal/process identity and start time,
   command/cwd, agent handle and worktree, role owner, or integration receipt.
   If already restored, record `completed` with the confirmed handle and
   evidence. If confirmed absent and safe to retry, record `pending` with that
   evidence before another attempt. If evidence cannot distinguish a completed
   action from a missing one, leave it `unknown`; do not duplicate it.
   Reconcile unresolved park outcomes too: a job or agent may never have
   stopped. Reuse an existing matching resource when appropriate, instead of
   spawning a duplicate. Resolve conflicting ownership without taking it.

4. For each ready `pending` item, check live capabilities and persist `begin
   --phase restore` **before** the action. Restore released roles only when
   available and still appropriate; start confirmed-absent jobs from their
   recorded commands/cwd; restore agents from the full note and saved context.
   Reuse an available agent with its documented follow-up operation, or spawn
   a replacement only after reconciling the original. Preserve recorded agent
   names where supported; record any host naming limit. No spawn capability
   means the agent remains pending, never "restored". Persist new handles and
   confirmed results immediately. A lost response remains uncertain. Available
   mail/dashboard acknowledgements and initial resume commands follow this
   same item ledger, rather than running again on every resume.

5. Continue independent ready items after an unavailable or failed action.
   Keep unresolved items and notes active. Archive with helper `archive` only
   after every required restore item is `completed`, or the user explicitly
   chooses to abandon specific remaining work and each such item is recorded
   `abandoned` with that instruction as evidence. Missing tools, elapsed time
   and a readable note are not abandonment. Archiving moves the native session
   directory into its park root's `archive/`. For adopted legacy state, the
   archived ledger acts as a receipt: the original manifest and notes stay
   untouched, and the same legacy record is excluded on repeated resume.

Report confirmed restorations, drift, pending/failed/unknown items and whether
state remains active or was archived. The filesystem journal prevents blind
repetition; host actions and journal updates are not one transaction. Do not
claim exactly-once execution or unverified live-host support.
