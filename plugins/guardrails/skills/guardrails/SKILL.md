---
name: guardrails
description: Turn a project's rules into checks that fail. Reads the Stage from the AGENTS.md system profile, proposes checks for that stage per language, wires them into scripts/verify.sh, proves each one fails when its rule is broken, and records them in docs/guardrails.md. Also upgrades checks when the Stage goes up, and audits existing repositories with /guardrails audit. Use only when the user runs /guardrails or $guardrails. Not for writing features or fixing a single failing test.
disable-model-invocation: true
---

# Guardrails

Agents copy what they see and skim what they read. A rule in `AGENTS.md` gets
skipped; a check that fails the build does not. This skill turns rules into
checks, scaled to the project's stage, and proves that each one bites.

The aim is to make automatic verification easy to adopt, not a straitjacket.
Every check can be loosened with a stated reason, and strictness grows with the
stage.

## Inputs

- **A project root** with `AGENTS.md` and a system profile `Stage:` line.
- **Optional `audit`**: `/guardrails audit` for an existing repository.

Required tools: Git, Bash, the project's build tools, and network access to each
tool's official documentation and release sources. Say what is missing; never
pretend a check ran.

## Sources: read them, never copy them

Read these from [agentic-dev](https://github.com/jprofessionals/agentic-dev) at
run time (a shallow `git clone` over HTTPS, or `gh api`):
`guidelines/verification.md`, `guidelines/testing.md`, `guidelines/simplicity.md`,
`guidelines/secrets.md`, `advanced/verification-at-scale.md`. If they cannot be read, stop and say so.

## Modes

| Situation | Mode |
| --- | --- |
| No `docs/guardrails.md`, only the greenfield smoke path | New project |
| No `docs/guardrails.md`, real code present | Audit procedure, even when invoked without `audit` |
| `docs/guardrails.md` records a lower stage | Upgrade |
| Same stage, but the stack changed (for example a frontend was added) | Audit procedure for the categories now missing |
| `docs/guardrails.md` records a higher stage than `AGENTS.md` | Stop and ask. Lowering checks is a risk decision for a human. |

In every mode you may create or edit files in the working tree, including
`scripts/verify.sh`, the CI workflow so that it calls only that script, and the
Stage line in `AGENTS.md` once the owner has answered. A human reviews them in
the pull request. Pushing and repository settings stay with the human.

## Checks per stage

| Category | poc | mvp | pilot, production |
| --- | --- | --- | --- |
| Formatting | yes | yes | yes |
| Build and tests | yes | yes | yes |
| Secret scan (never bypassed) | yes | yes | yes |
| Dependency vulnerability scan | yes | yes | yes |
| Lint with the tool's recommended rules | | yes | yes |
| Strict compiler mode (warnings as errors, `strict` in TypeScript) | | yes | yes |
| Null safety | | yes | yes |
| Architecture and module boundaries | | yes | yes |
| Contract between backend and frontend (API spec drift, generated client) | | | yes, when both live in the repository |
| End-to-end smoke test through the real backend | | | yes |

Categories, not tools. The language files suggest tools for each one.

## Workflow

Track the steps as a checklist. Use the `dashboard` skill when available.

### 1. Read the profile

Read `Stage:` from the `AGENTS.md` system profile, and choose the mode from the
table above.

- **Don't** guess a missing stage. Bad: "No Stage line; this looks like an mvp."
  Good: "There is no Stage line in `AGENTS.md`. Which stage is this: poc, mvp,
  pilot or production?"

### 2. Detect the stack

Find the languages, build tools and frontend from the build files. Load the
matching files: [java.md](references/java.md), [kotlin.md](references/kotlin.md),
[typescript.md](references/typescript.md), [javascript.md](references/javascript.md).
For any other language, say that it is not covered yet and ask before going on.

### 3. Propose a check plan

Read [references/check-plan.md](references/check-plan.md). Show one table: each
category the stage needs, the tool, why, what it catches, and whether it adds a
dependency. Install nothing until the owner approves.

- **Don't** paste configuration from memory or from another project. Bad: an
  `.eslintrc` recalled from the last project. Good: the tool's current
  recommended setup, looked up today, with the source in the report.
- **Don't** add checks for a stage the project is not at. Bad: an end-to-end
  suite in a poc. Good: the poc row of the table, nothing more.

### 4. Wire the checks

Configure each tool and add it to `scripts/verify.sh`. Fast checks also run under
`scripts/verify.sh --fast`. The CI workflow calls `scripts/verify.sh` and nothing
else.

- **Don't** add a second entry point. Bad: `npm run lint` in CI next to
  `scripts/verify.sh`. Good: one script, the same locally and in CI.

### 5. Handle existing violations

Read [references/existing-code.md](references/existing-code.md). For each rule,
clean the codebase first; set a baseline only where that is hard. In a new
project, the greenfield smoke path can break new rules too (for example field
injection); fix it in its own commit before the checks. There are no old
violations to observe, so new checks are enforced at once; observe mode is for
existing code.

- **Don't** silence old violations one by one without a reason. Bad: 300
  suppression comments that say nothing. Good: fix what can be fixed, then one
  recorded baseline and a drafted cleanup issue.

### 6. Prove each check bites

Read [references/proof.md](references/proof.md). For each check: a deliberate
violation, run only that tool, see a clear failure, remove the violation. Then
one full `scripts/verify.sh`, green.

- **Don't** add a check you have not seen fail. Bad: "Null safety configured."
  Good: "Passing `null` to `book(Desk)` failed with: `[NullAway] passing
  @Nullable parameter`. Removed; verify green."

### 7. Record the checks

Write `docs/guardrails.md` from [the template](assets/guardrails.md). Point
`AGENTS.md` at the verify command, `docs/guardrails.md` and the exception rule,
and replace any placeholder lines `/greenfield` left for checks ("not set up
yet"). Record the tool versions and their sources as one decision log entry.

- **Don't** restate configuration in `AGENTS.md`. Bad: a list of every lint rule.
  Good: "Run `scripts/verify.sh`. What it checks and how to make an exception:
  `docs/guardrails.md`."

### 8. Add the agent hook

Read [references/agent-hook.md](references/agent-hook.md). It runs
`scripts/verify.sh --fast` when the agent stops and sends the agent back on
failure, at most three times.

- **Don't** run the full verify in the hook. Bad: a five-minute test suite on
  every stop. Good: format and lint on changed files, in seconds.

### 9. Report, then stop

1. **Added:** each check, its tool and its proof.
2. **Baselines and exceptions:** what, why, and the drafted cleanup issues.
3. **Left for a human:** approving the drafted issues, trusting the agent hook
   once per developer, and any check that could not be proven.

Write no feature code, not even as an example.

## Exceptions

An exception in the code uses the tool's own suppression syntax and carries a
reason next to it. Where the tool can enforce that a reason is present, turn
that on. Turning a whole check off is a change to `docs/guardrails.md` and the
tool config in the same pull request, which the merge policy sends to a human.

- **Don't** loosen a check to get a green run. Bad: lowering a rule to a warning
  because the build failed. Good: "This rule fails on generated code. Exclude
  `target/generated-sources` with that reason, or keep it?"

## The /greenfield contract

Invoked as `/guardrails` from the project root, with no argument. It reads the
Stage from the `AGENTS.md` system profile. From then on it owns what
`scripts/verify.sh` runs. CI keeps calling only that script. Run it again when
the Stage goes up.

## Verify the result

Before step 9, check and report:

- Every check in the plan was seen to fail on a deliberate violation, and every
  violation was removed.
- A full `scripts/verify.sh` run passed, and CI calls only that script.
- `scripts/verify.sh --fast` runs the fast checks, and exits 64 on an unknown
  argument.
- `docs/guardrails.md` lists every check, its proof, exception and baseline, and
  the stage.
- `AGENTS.md` points to `docs/guardrails.md` without restating configuration.
- No feature code was written and no outward-facing action was taken.
