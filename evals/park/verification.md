# Park 0.4.0 verification

This record distinguishes deterministic checks, model-driven exercises and
live CLI checks. It is self-contained: unpublished review reports, raw session
transcripts, credentials and temporary evidence paths are not required to
read it. Only synthetic sessions and fixture-owned resources were exercised.
Normal agent installations and existing parked sessions were left intact.

New code adapters and recovery plans are covered separately in the
[0.5.0 adapter verification](adapters-verification.md).

## Environment

Latest local verification: 2026-10-19, Linux x86_64 (kernel 7.0),
Python 3.12.3, Node.js 22.23.3, Bash 5.2.21, Git 2.54.0, Codex CLI 0.163.0
and Claude Code 2.1.303.
These results establish this environment only; macOS and Windows were not run.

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
| actionlint 1.7.12 on `.github/workflows/checks.yml` | Passed locally; the workflow later passed on GitHub on 2026-11-29 |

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

## Model-driven exercises actually run on 2026-10-17

An independent agent followed the revised skill in isolated temporary config
roots with synthetic UUIDs. These were tool-executed instruction exercises,
not a run of every scenario in `evals.json`.

1. Explicit park, explicit resume, then repeated resume with an owned watcher
   and teammate using the current collaboration interface. Durable intent
   preceded effects; the note survived; missing shutdown produced an honest
   partial pause. Resume reused the available original agent and started one
   watcher, then archived confirmed restoration. Repeated resume did nothing.
   Observed evidence: helper revisions preceded effects, the returned agent
   note appeared in the ledger, and the owned terminal reported exit 130
   during cleanup.
2. Explicit resume and repeated resume from a legacy Codex Markdown manifest
   under an isolated Claude config. Native adoption preserved relative/absolute
   note resolution and all original bytes. One watcher started; its native
   archived receipt prevented a second start. Observed evidence: original
   manifest/note hashes stayed equal, one new watcher handle was recorded,
   and repeated lookup returned no active record.

Both exercises cleaned up their own watcher terminals with confirmed exit.
No shutdown is claimed for the available completed teammate. The first ran
before final legacy/isolation refinements; the second exercised native legacy
adoption after those changes. Final executable regressions passed afterward.
Raw local transcripts are deliberately excluded because they contain local
paths and session details. These summaries describe observed results, not a
reproducible model-suite pass.

## Installed CLI restart exercises on 2026-10-19

Both hosts registered this checkout's marketplace and installed Park 0.4.0
successfully in new isolated configuration directories. An authenticated turn
created a real session UUID on each host. Normal configuration and plugin
registry hashes were compared before and after testing.

| Check | Codex 0.163.0 | Claude Code 2.1.303 |
| --- | --- | --- |
| Fresh local marketplace registration and plugin installation | Passed | Passed |
| Installed skill invoked explicitly to park a synthetic task | Passed | Passed |
| Installed reminder hook discovered | Passed | Passed |
| Normal UI review/trust persisted in isolated configuration | Passed using `/hooks`; no bypass flag | No equivalent Codex trust step required |
| Separate CLI process reopened actual recorded UUID | Passed with `codex exec resume` | Passed with `claude -p --resume` |
| Interactive UUID reopening after restoration | Passed with `codex resume` | Passed with `claude -r`; completed first-run UI and workspace trust |
| Reminder supplied; checkpoint bytes unchanged and task not executed | Passed | Passed |
| Explicit restore created required marker and archived completed ledger | Passed | Passed |
| Repeated resume preserved marker bytes, inode and modification time | Passed | Passed |

The fixture task created a marker containing `RESTORED`. It was absent after
parking and after reminder-only reopening. Each restore journal showed a
persisted attempt before file creation and a confirmed result before archive.
Repeated resume selected no active state and left the marker unchanged.
These are model-driven live CLI checks with filesystem assertions, separate
from the deterministic regression suite. See the [repeatable protocol](../../docs/host-smoke-test.md).

Codex's trust dialog displayed the installed Park command and `resume` matcher;
trust was saved under the isolated `CODEX_HOME` and used by later processes.
Its temporary-home helper-alias warning did not prevent installation or these
checks. An initial TUI attempt needed an explicit workspace-write sandbox
before accepting additional writable test directories. Claude's initial park
encountered permission denials and recovered by writing the plan inside its
test workspace. An initial launcher also exposed source text through stdin;
it was not executed. A clean repeat with closed stdin and a new session passed
the entire Claude workflow. Its restricted tool allowlist denied five initial
commands; alternative allowed commands completed parking. The test launcher
removed leftover fixture plan files during cleanup.

No real agent lifecycle, background job or role was involved in these CLI
tests. The fixture declared its empty inventory; unavailable enumeration was
recorded rather than presented as a verified host-wide inventory. This tests
local-checkout installation, not installation from GitHub. Interactive UUID
reopening also displayed the saved conversation on both hosts; the park/restore
turns themselves ran noninteractively. An operating-system reboot was not tested.

## Publication security checks

Gitleaks 8.30.1, with default detection rules and redacted output, found no
secrets in an export of the files prepared for publication
(`gitleaks dir --redact`). No allowlist or suppression was added. Scanner
results do not prove the absence of all sensitive content.

The Gitleaks and actionlint release archive SHA-256 digests were checked
against their official GitHub release metadata before execution. Root and
plugin MIT license files match byte for byte. The maintainer approved MIT
redistribution on 2026-10-20, as recorded in
[provenance](../../docs/provenance.md). The [security policy](../../SECURITY.md)
directs vulnerability reports to GitHub's private vulnerability reporting.

## Authored scenarios and remaining limits

At the 0.4.0 verification, `evals.json` contained 35 behavioral scenarios, including both earlier Codex
and current collaboration interfaces, unsupported Claude tools, missing
capabilities, identity collisions, interruptions and partial/repeated resume.
All scenarios were reviewed and their JSON validated; the complete model
evaluation suite was **not run**. Deterministic ledger tests simulate unavailable
operations; they cannot establish instruction compliance for every host.

Claude agent lifecycle operations and real Agent Mail/dashboard restoration
were not exercised. The legacy fixture was authored in the historical format,
not emitted by an installed old version. Available host evidence determines
whether uncertain effects can be reconciled; unresolved items stay recoverable.
Host actions and journal writes are separate operations, with no exactly-once
execution guarantee.
