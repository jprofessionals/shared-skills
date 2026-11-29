# Park

Explicitly settle a session before exiting, then explicitly restore its
recorded work later. Park reports confirmed outcomes, pending work and unknowns.

```text
/park [reason] [--wait <minutes>] [--keep-role]     Claude Code
/park resume
$park [reason] [--wait <minutes>] [--keep-role]     Codex
$park resume
```

Use qualified `park:park` forms if another command claims the name. See the
[repository setup](../../README.md#install-from-this-checkout) for installation;
editing this checkout does not install or update an agent.
After adding the checkout's marketplace, install with
`/plugin install park@jpro-shared-skills` (Claude Code) or
`codex plugin add park@jpro-shared-skills` (Codex).

## Behavior

Restart/exit requests never invoke Park automatically. The resume hook only
reminds the user to invoke Park resume. It never starts jobs, acquires roles,
spawns agents or archives state. Invocation policies are explicit-only on both
hosts. Existing session names are preserved; CLI resume commands use the actual
session UUID, or the host picker when unavailable. `latest` is a storage key,
never a CLI resume target.

Parking inventories owned resources, captures repository/task context, and
**writes a recovery checkpoint before any consequential action**. It records
intended actions, commands, cwd and resource identities first, then persists
an in-progress entry before each action and its confirmed result afterward.
Interrupted parking leaves an active partial checkpoint. The user gets counts
of confirmed outcomes and a list of unresolved work, rather than an unconditional
claim that everything stopped.

Agent handling follows tools actually available in the current runtime.
Messaging, follow-up turns, waiting, interruption and shutdown are distinct.
The shared skill describes the current `collaboration` interface and permits
older Codex or Claude tools only if actually exposed with suitable semantics.
It requests agent checkpoints within a bounded deadline (default five minutes,
`--wait` overrides), retains note text and last known state, and never infers
shutdown from a reply or an interrupted turn. Missing enumeration does not
mean there are no agents.

Explicit restoration reconciles uncertain effects before retrying. Each job,
agent, role, integration action and initial resume command has independent
park/restore progress. Completed items are skipped on repeated resume. Failed
or unavailable items remain recoverable while other ready items can proceed.
A readable agent note does not mean the agent was restored. State is archived
only after all required items have confirmed outcomes, or the user explicitly
abandons the remaining items. Saved notes and commands do not grant new authority.

Agent Mail, dashboards and other integrations are conditional on availability.
`--keep-role` records a retained role; otherwise a role actually held can be
released and later reacquired. No role or integration is invented when absent.

## Optional code adapters

The bundled `park-runtime.py` can inspect resources, prepare `plan.json`, and
explicitly pause/resume supported items **without a model turn**. Agent Mail
and dashboard lifecycle calls live in small optional adapter modules. Neither
integration is required or installed automatically. Agents still use exposed
host tools for checkpoint messages and lifecycle actions.

Codex's experimental App Server API can enumerate a loaded thread's terminal
handles, commands and cwd, and terminate an individual terminal. It requires
an existing socket and optional Python `websockets (tested: 16.0)`. A comparable Claude
terminal interface is not implemented. Registered Linux workers use PID,
boot/start-time and UID checks with pidfd signalling. Only explicitly owned
resources are eligible; arbitrary system processes are never auto-discovered.

Every stopped job needs an explicit restart argv/cwd; observed command text
is never evaluated as shell code. The immutable plan records resources and
recovery commands; the atomic checkpoint records actual progress. Missing
capabilities and uncertain starts remain recoverable. The runner never
archives automatically. See [usage, schema and adapter limits](skills/park/references/runtime.md).

## State and legacy compatibility

```text
<host-config>/projects/park-v2-<sha256(canonical-project-path)>/park/
  <session-id>/plan.json          Recovery recipe
  <session-id>/checkpoint.json    Action progress
  archive/<session-id>-<unique-suffix>/...
```

| Host | Config | Own session variable |
| --- | --- | --- |
| Codex | `CODEX_HOME`, default `~/.codex` | `CODEX_THREAD_ID` |
| Claude Code | `CLAUDE_CONFIG_DIR`, default `~/.claude` | `CLAUDE_CODE_SESSION_ID` |

The project path is the physical Git worktree root, or physical cwd outside
Git. Symlinks and Git subdirectories share an identity; linked worktrees are
distinct. The full SHA-256 of that path replaces lossy slash-to-hyphen slugs.
With Git unavailable, physical cwd is the only identity the helper can establish.
The parking workflow, explicit resume and hook all use the same resolver.

Lookup validates each candidate's recorded absolute Repo using the same
normalization. A legacy slug alone never proves identity. Missing, foreign,
malformed and ambiguous records remain intact and are reported. The hook
checks only exact sessions. Explicit resume prefers valid exact sessions,
then considers only this project's valid candidates by parked timestamp.
Native config precedes legacy locations for exact matches and timestamp ties;
within a config, the new identity precedes legacy slugs. Conflicting exact
matches or newest timestamp ties within a tier remain ambiguous.

Codex also reads old state under custom `CLAUDE_CONFIG_DIR` and default
`~/.claude` when different, without manual migration. Claude reads only its
own config. Legacy slug candidates cover the invocation cwd, its physical path
and canonical project root. New JSON checkpoints belong only to their native
host config; legacy compatibility reads Markdown manifests. Legacy manifests
and agent notes are read **in place**: relative paths resolve from the manifest directory and absolute paths
remain absolute. Explicit resume creates an atomic ledger in the native host
config, with a content/path fingerprint and reference to the original manifest.
Adopted outcomes start unknown because earlier attempts may have had effects
without recording them. Archive moves the native ledger after resolution; it
acts as a receipt that prevents adopting the same legacy record again. The
original manifest and notes remain untouched. Every Codex state write, including
legacy restoration progress, stays under `CODEX_HOME`.

The authoritative new record is `checkpoint.json`. It stores task/repository
context, capabilities/limitations, and per-item `pending`, `in_progress`,
`unknown`, `completed`, `failed` or explicitly `abandoned` outcomes with evidence.
See the [checkpoint commands and schema](skills/park/references/checkpoints.md).
The state helper performs local state operations only. The optional runtime
executes supported adapters; other host actions remain in the skill.

## Known limits

- Runtime: Bash and Python 3 on POSIX, with local filesystem locking and atomic
  rename. Git is needed to identify worktrees/subdirectories. Without Python,
  the hook silently skips its reminder and the workflow cannot journal actions.
- The checkpoint update and a host action cannot be committed together. A lost
  tool reply requires reconciliation; no exactly-once guarantee is made. If
  live evidence is unavailable, uncertainty remains active for later recovery.
- Agent shutdown/spawn and job/role enumeration depend on the current host's
  exposed capabilities. The shared workflow is not proof that every Claude,
  Codex or other host implements those operations.
- Hooks depend on host support and trust. If a managed/read-only configuration
  prevents hook trust from being saved, use explicit Park resume. Do not edit
  managed dotfiles as a side effect of Park. Installation itself can also need
  writable host configuration; see repository setup for managed config.
- Forked/new/cleared sessions may have a different UUID. Use explicit resume's
  validated project fallback. Run CLI resume from the recorded repo directory;
  a reminder in another project cannot identify this park.
- Legacy records whose Repo is missing, ambiguous or no longer resolves to the
  current project require inspection. They are retained, never guessed or
  silently migrated. Legacy parks created from a different cwd alias may need
  their original invocation path for discovery.

## Verification and package files

The manifests have matching version/description and MIT licensing. Hook
configuration stays host-specific:

```text
.claude-plugin/plugin.json       Claude Code manifest
.codex-plugin/plugin.json        Codex manifest
skills/park/SKILL.md             Shared explicit-only workflow
skills/park/agents/openai.yaml   Codex explicit-only invocation policy
skills/park/references/          Checkpoint command contract
hooks/hooks.json                Claude reminder entry point
hooks/codex.json                Codex reminder entry point
scripts/park-resume-hook.sh      Read-only hook wrapper
scripts/park-state.py            Shared identity, lookup and atomic journal
scripts/park-runtime.py          Explicit plan/adapter executor
scripts/adapters/                Optional host and integration modules
```

Run from the repository root:

```sh
node scripts/validate.mjs
bash -n plugins/park/scripts/park-resume-hook.sh tests/park/park-resume-hook.test.sh
python3 -B tests/park/park-state.test.py
python3 -B tests/park/park-runtime.test.py
bash tests/park/park-resume-hook.test.sh
git diff --check
```

Script tests use temporary configs/workspaces and fixture-owned processes;
no installed plugin, real role or existing park is changed. Behavioral scenarios
in `evals/park/evals.json` require separate model-driven runs. Passing script
tests does not demonstrate live Claude/Codex installation, hook trust, shutdown,
or integration behavior. Session naming and cross-machine state sync remain
outside Park's scope.

See the [0.5.0 adapter verification](../../evals/park/adapters-verification.md) and
[0.4.0 host verification evidence](../../evals/park/verification.md) for
executed checks, isolated model exercises and remaining limits.
