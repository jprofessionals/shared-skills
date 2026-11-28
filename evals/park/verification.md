# Park 0.4.0 verification

Verified locally on 2026-10-17 against the four validated findings of an
expert review. Existing work and review reports were preserved. No plugin
installation, real parked-session changes, unrelated process stops, real role
releases, commit, push or publication was performed. MIT licensing remains
unchanged.

## Executable checks

| Check | Result |
| --- | --- |
| `python3 -B tests/park/park-state.test.py` | 31 tests passed |
| `bash tests/park/park-resume-hook.test.sh` | 22 checks passed |
| `node scripts/validate.mjs` | Both host manifests and marketplace consistency passed; one plugin |
| `claude plugin validate --strict --json .` | Success; no errors, warnings or advice |
| `claude plugin validate --strict --json plugins/park` | Success; no errors, warnings or advice |
| Bash syntax, Python in-memory compilation, `node --check scripts/validate.mjs` | Passed |
| JSON parsing, unique behavioral eval IDs/names, local documentation links, whitespace | Passed |

Regression coverage includes the reproduced slash-slug collision, symlink and
Git worktree normalization, native/legacy precedence and ambiguity, foreign
records, legacy notes and native archive receipts, host isolation, interrupted
atomic writes, lost update replies, partial restoration, uncertain retries,
missing agent operations, failed role restoration and repeated resume. The
helper lifecycle test starts/stops only its own temporary worker. Hook tests
execute both packaged hook commands and verify state stays byte-identical.

The generic skill-creator `quick_validate.py` rejects the existing Claude
`disable-model-invocation` frontmatter key because its whitelist omits it.
That explicit-invocation control is retained. The repository validator accepts
it. Native Claude validation reports manifest success with empty `contents`;
it does not prove skill-body validation. The installed Codex CLI exposes no
plugin validation command; its metadata is checked by the repository validator.

## Model-driven exercises actually run

An independent agent followed the revised skill in isolated temporary config
roots with synthetic UUIDs. These were tool-executed instruction exercises,
not a run of every scenario in `evals.json`.

1. Explicit park, explicit resume, then repeated resume with an owned watcher
   and teammate using the current collaboration interface. Durable intent
   preceded effects; the note survived; missing shutdown produced an honest
   partial pause. Resume reused the available original agent and started one
   watcher, then archived confirmed restoration. Repeated resume did nothing.
   Evidence: a local exercise report, with raw helper transcripts, snapshots,
   responses and terminal events alongside it.
2. Explicit resume and repeated resume from a legacy Codex Markdown manifest
   under an isolated Claude config. Native adoption preserved relative/absolute
   note resolution and all original bytes. One watcher started; its native
   archived receipt prevented a second start. Evidence: a local legacy exercise
   report, with hashes, process observations, helper transcripts and snapshots
   alongside it.

Both exercises cleaned up their own watcher terminals with confirmed exit.
No shutdown is claimed for the available completed teammate. The first ran
before final legacy/isolation refinements; the second exercised native legacy
adoption after those changes. Final executable regressions passed afterward.
The evidence reports were temporary local artifacts and are not published.

## Authored scenarios and remaining limits

`evals.json` contains 35 behavioral scenarios, including both earlier Codex
and current collaboration interfaces, unsupported Claude tools, missing
capabilities, identity collisions, interruptions and partial/repeated resume.
All scenarios were reviewed and their JSON validated; the complete model
evaluation suite was **not run**. Deterministic ledger tests simulate unavailable
operations; they cannot establish instruction compliance for every host.

Live CLI exit/restart, actual session UUID reopening, installed-hook trust,
Claude agent lifecycle operations and real Agent Mail/dashboard restoration
were not exercised. The legacy fixture was authored in the historical format,
not emitted by an installed old version. Available host evidence determines
whether uncertain effects can be reconciled; unresolved items stay recoverable.
Host actions and journal writes are separate operations, with no exactly-once
execution guarantee.
