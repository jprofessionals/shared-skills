# Park 0.5.0 preview

Park can now inspect, plan and execute supported resource actions through
optional code adapters without a model turn. Agent Mail roles and Codex
dashboard reply watchers are separate modules; neither integration is required.

An immutable `plan.json` records resource identities, restart argv/cwd and
exact continuation commands before the mutable checkpoint is created. The
runner reads the checkpoint before effects, journals each attempt, reconciles
uncertain results and skips confirmed outcomes. It never archives automatically.

Codex loaded-thread terminal enumeration and individual termination use its
experimental App Server API and optional Python `websockets (tested: 16.0)`. Explicitly
registered Linux processes use boot/start-time/UID identity and pidfd signals.
Every job requires a restart recipe before stop; command text is never passed
to a shell automatically. Restored jobs are detached local processes, not new
Codex terminal handles. A Codex terminal whose stop was confirmed restarts from
a fresh session even when the old thread is no longer loaded. A live PID does
not establish application readiness.

Agent checkpoint/lifecycle work still uses exposed host tools; no deterministic
subagent or Claude terminal adapter is claimed. Missing capabilities, conflicting
ownership and uncertain starts remain recoverable. Existing identity, legacy
lookup, host config separation, explicit invocation and reminder-only hooks
are preserved. No dependency is installed by Park.

See [adapter usage](../../plugins/park/skills/park/references/runtime.md),
[verification evidence](../../evals/park/adapters-verification.md), and the
[previous release](park-v0.4.0.md).
