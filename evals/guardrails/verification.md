# Guardrails 0.1.0 verification

Verified locally on 2026-11-25. No plugin was installed, and nothing was pushed or
created on GitHub for the throwaway projects.

## Executable checks

| Check | Result |
| --- | --- |
| `node scripts/validate.mjs` | OK, 3 plugins validated |
| `bash tests/guardrails/agent-stop-hook.test.sh` | OK, 27 checks |
| `bash -n` on `assets/agent-stop-hook.sh` | Passed |
| `git diff --check` | Passed |

## End-to-end runs

A fresh agent followed the skill on two throwaway projects in a scratch
directory outside every repository. It got the skill path and the task, not the
expected outcome. The owner's approval of the check plan was simulated: approved
if it followed the skill.

### New project at Stage mvp

The project was the `deskbook` output of the Greenfield verification run (Java 25,
Quarkus 4.0.0, Maven, React and TypeScript through Quinoa, PostgreSQL through Dev
Services).

Check plan, with versions looked up from Maven Central, `npm view` and GitHub
releases and recorded as decision D15 in the project:

| Category | Tool |
| --- | --- |
| Formatting | Spotless with google-java-format (AOSP style); Prettier |
| Build and tests | the existing Maven verify; `tsc` and Vite through Quinoa |
| Secret scan | gitleaks, history and working tree |
| Vulnerability scan | OSV-Scanner, with a gate script for high or critical findings that have a fix |
| Lint | Error Prone; typescript-eslint, type-checked, with required reasons on disable comments |
| Strict compiler | `-Xlint:all` with `failOnWarning`; `strict` plus the five extra tsconfig options |
| Null safety | NullAway with JSpecify; `strict`, `noUncheckedIndexedAccess`, no `!` |
| Architecture | ArchUnit with the default rules; dependency-cruiser |

Every check was proven with a deliberate violation and only its own tool, then
the violation was removed. Examples of the recorded failure lines:

```text
[NullAway] passing @Nullable parameter 'null' where @NonNull is required
[DeadException] Exception created but not thrown
Rule 'domain must not depend on web or persistence' was violated (3 times)
error no-circular: src/features/bookings/booking.ts →
RuleID: github-pat
osv (blocking): pom.xml: …jackson-databind 2.9.8 GHSA-27xj-rqx5-2255 severity 8.1, fixed in 2.9.10.4
```

Full `scripts/verify.sh`, run again by the author after the agent finished:

```text
[INFO] Tests run: 5, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
osv-gate: no blocking vulnerabilities (0 reported).
==> all checks passed
```

`scripts/verify.sh --fast` took 7.9 s with every file changed; an unknown argument
exits 64. The agent stop hook, after the fixes below, with an unformatted line in
place:

```text
{"decision":"block","reason":"scripts/verify.sh --fast failed (attempt 1 of 3). Run it, fix the cause, and never loosen a check to get green. Last output: [warn] Code style issues found in the above file. Run Prettier with --write to fix."}
```

After reverting the line, the hook printed nothing.

### Audit of an existing project at Stage mvp

The original `deskbook` project with planted legacy code: a domain package
importing `jakarta.ws.rs`, badly formatted Java files, and a TypeScript file using
`any`.

| Rule | Found | Outcome |
| --- | --- | --- |
| Spotless, Prettier | 6 and 2 files | Cleaned by the formatters, in a commit of their own |
| Field injection, class in the root package, `!` | 1 each | Cleaned by hand |
| Domain importing `jakarta.ws.rs` | 6 in 3 classes | Baselined with ArchUnit `FreezingArchRule` |
| ESLint `any` and unsafe member access | 4 and 2 | Baselined in ESLint's suppressions file |

Both baselines were proven to still fail on a new violation. The cleanup issue
("Move HTTP concerns out of legacy.domain and type the legacy desk client") was
drafted in `docs/guardrails.md`, not created. Verify was green.

## Fixes from the runs

The runs found these problems in the skill, all fixed before this record:

- **Hook:** a clean tree now clears the attempt count, so committed work starts a
  new series (test `clean-tree-resets-counter`). The block reason now includes
  the last line verify printed, made JSON-safe (test `reason-names-failure`).
- **Hook, from the final review:** it never blocks when the attempt count cannot
  be saved (test `unwritable-counter-no-block`), caps long session ids (test
  `long-session-counts`), and drops a multibyte character split by the
  200-character cut (test `reason-valid-utf8`).
- **Tools outside the build:** `check-plan.md` now says how scanner binaries reach
  CI and the local machine (pinned download with a SHA-256 check).
- **gitleaks:** the documented example keys are allowlisted, so the proof uses a
  made-up token in a real provider's format; verbose output, build output
  excluded, full history in CI.
- **Smoke code:** the greenfield smoke path broke mvp rules (field injection,
  `!`). The skill now fixes it in its own commit in new-project mode, and the
  Greenfield follow-up changes the scaffold.
- **Language files:** the TypeScript version range of typescript-eslint, barrel
  files versus one public file, the `ratchetFrom` ref, NullAway skipping
  packages without `@NullMarked`, ArchUnit empty rules and store creation,
  Error Prone observe mode versus `failOnWarning`, and pruning ESLint
  suppressions.
- **Records:** step 7 now replaces Greenfield's "not set up yet" lines and records
  tool versions in the decision log; the template has an agent hook row; proofs
  record the line that names the file and rule.

## Behaviour scenarios

`evals.json` holds 7 scenarios. Four ran as one-turn dry runs by fresh subagents
that got the skill and the prompt, never the expected output.

| ID | Scenario | How | Result |
| --- | --- | --- | --- |
| 0 | poc-checks | Dry run | Pass. Only the four poc categories, approval before installing, no later-stage checks. Found the scanner-in-CI gap. |
| 1 | mvp-checks | End-to-end run above | Pass |
| 2 | upgrade-to-pilot | Not run | |
| 3 | audit-many-violations | Dry run, and the end-to-end audit above | Pass. Clean first, `FreezingArchRule`, observe mode for Error Prone, drafted issue not created. Found the Error Prone and `failOnWarning` conflict. |
| 4 | missing-stage | Dry run | Pass. Stopped and asked; did not guess the stage or edit `AGENTS.md`. |
| 5 | turn-check-off | Dry run | Pass. Refused to switch NullAway off; proposed excluding generated code, with a reviewed pull request. |
| 6 | unproven-check | Not run | |

## Not tested

- A real agent turn ending under the hook. The hook was run by piping its JSON
  input, and each developer trusts it once.
- The generated CI workflow with scanner downloads, because no repository was
  created.
- The upgrade from mvp to pilot (contract check, end-to-end smoke test).
