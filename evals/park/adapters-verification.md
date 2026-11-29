# Park 0.5.0 adapter verification

Local verification on 2026-10-20, Linux, Python 3.12.3, Codex 0.163.0.
This supplements the [0.4.0 host verification](verification.md); those older
installation/model results are not a new 0.5.0 installation run.

## Executable regressions

- `python3 -B tests/park/park-runtime.test.py`: 30 tests passed.
- `python3 -B tests/park/park-state.test.py`: 31 tests passed.
- `bash tests/park/park-resume-hook.test.sh`: 22 checks passed.

Adapter tests use isolated configs, mocked integration CLIs and their own
Linux worker. Coverage includes immutable plans and checkpoint interruption,
missing adapters/identities, unsupported Claude inventory, project/host/session
binding, explicit ownership, missing restart recipes, process pause/resume,
partial and repeated restoration, uncertain starts including stale earlier
PIDs, reuse of an unstopped original, executor locking, malformed resource/ID rejection, reconciliation of a returned
live handle even when old inventory is unavailable, mail owner conflicts,
new-session role acquisition, watcher stop/rearm, inactive watchers, old-session
watcher conflicts, delivery in progress, Codex pagination/handle reuse and
single-terminal termination, and the actual code-only plan/pause/resume CLI
with repeated resume and unresolved manual inventories. No real role or dashboard lifecycle was changed.

## Live code-only exercise

The installed Codex CLI's generated experimental JSON schema was inspected.
The new adapter connected to the existing App Server WebSocket, initialized
experimental capability and listed this loaded thread's background terminals.
The first read-only check returned zero; this was a successful API response,
not an assumption that every kind of background work was absent.

A uniquely marked terminal was then created specifically for the test. An
isolated temporary config and workspace held its plan and ledger. The runner:

1. Found exactly that terminal by its unique marker and retained its actual
   process/item/thread handle and command/cwd metadata.
2. Wrote plan and checkpoint, durably marked the attempt, requested individual
   termination through the real API and confirmed absence.
3. Started one Linux replacement from explicit argv/cwd and recorded its live
   boot/start-time/UID identity.
4. Repeated resume and verified checkpoint bytes stayed identical, with no
   duplicate start.
5. Explicitly archived the resolved fixture, retained its plan, stopped only
   the replacement process and confirmed cleanup.

This exercise required no model turn for any adapter operation. The optional
`websockets` dependency was supplied to the isolated test harness from an
already installed package; normal Python/agent installations were unchanged.
No unrelated processes, real roles, existing dashboards or parked sessions
were altered. No operating-system reboot was performed.

## Limits and behavioral evaluations

Agent Mail and dashboard adapters were verified against inspected installed
CLI source/contracts and mocked state transitions, not live role release or
watcher rearming. Their schemas/CLI contracts can change. Mail ownership inspection and acquire
are separate calls; the installed CLI can reap a dead owner in acquire, so a
concurrent ownership change cannot be excluded atomically. The adapter refuses
other owners it observes and uses no takeover command. Linux process checks
establish only process identity/liveness, not readiness or in-memory restoration.
Codex terminal API support is experimental and limited to a loaded thread.
A new process is not registered as a Codex terminal. macOS process execution,
Windows, Claude terminal enumeration and script-driven agent lifecycle were
not implemented or tested. Missing support stays pending/unknown.

`evals.json` now contains 42 authored behavioral scenarios. Seven new scenarios
cover optional code adapters, deterministic terminal discovery, immutable plans,
lost responses, watcher scope, unsupported Claude APIs and native role identity.
Their JSON and assertions were reviewed; the complete model-driven suite was
**not run**. These executable tests and the live code-only fixture do not prove
that every model/host will follow the skill correctly.

## Package and syntax checks

`node scripts/validate.mjs` passed with consistent 0.5.0 manifests and marketplace
metadata. Both `claude plugin validate --strict --json .` and the command against
`plugins/park` passed without errors, warnings or advice. As before, native
Claude validation reports empty `contents`; this is not a full skill-body eval.
Codex has no installed plugin validation command; repository checks cover its
metadata. Bash/Python/Node syntax, JSON and unique eval IDs/names passed.
Local Markdown file links, whitespace and actionlint 1.7.12 passed. GitHub CI
includes the new regressions. Hosted CI later passed on the pull request and on
`main` after the merge, on 2026-11-29. No installation, commit,
push or publication was performed. Gitleaks 8.30.1 found no secrets in an
export of the publishable files; generated local test artifacts were excluded.
