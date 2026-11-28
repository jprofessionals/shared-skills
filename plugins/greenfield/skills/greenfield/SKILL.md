---
name: greenfield
description: Start a new JPro project from an idea. Shapes the idea with the owner, settles the recurring start-up decisions in one round with defaults, scaffolds the default stack with freshly pinned versions, prepares GitHub templates and a human-run setup script, invokes /guardrails, and drafts the first issues. Use only when the user runs /greenfield or $greenfield. Not for adding features to an existing project.
disable-model-invocation: true
---

# Greenfield

Takes a new project from an idea to a verified, documented scaffold and a set of
drafted first issues, in one prepared round of owner decisions. It carries
practice, not versions: every run looks up current stable versions and pins them.

It stops before features. The output is a project an agent can start working in,
plus a list of what only a human can do.

## Inputs

- **An idea**: a few sentences about the problem and who has it.
- **A project name**: used for the directory, the Maven coordinates, the Java
  package and the repository. If none is given, propose one in step 2.
- **An owner** who can answer questions in this session.
- **Optional:** a base starter (local path or git URL) and a target directory.
  Default target: the current directory if it is empty; otherwise ask.
  If the target already holds a project, stop: this skill is for new projects.
  Suggest `/guardrails audit` for an existing one.

Required tools: Git, network access to official release sources, and the build
tools of the chosen stack (default: JDK 25, Maven, Node.js) or a container runtime
that provides them. Optional: `product-shaping`, `grill-me`, `dashboard` and
`/guardrails` skills, `gh` for creating issues after approval, and JBang for the
Quarkus Agent MCP. Say which are missing; never pretend a missing skill ran.

## Sources: read them, never copy them

JPro's practice lives in [agentic-dev](https://github.com/jprofessionals/agentic-dev).
Read these at run time and take rules and paste-block wording from them, not from
this skill or memory. Use a shallow `git clone` over HTTPS
(`https://github.com/jprofessionals/agentic-dev.git`) into a scratch directory,
or `gh api`.

- `guidelines/system-profile.md`, `guidelines/locked-choices.md`,
  `guidelines/domain.md`, `guidelines/security.md`
- `templates/challenge-the-task.md`, `templates/example-agents-file.md`,
  `templates/agent-block.md`
- `advanced/verification-at-scale.md`

If they cannot be read, stop and say so. A generated `AGENTS.md` without them is
a guess.

## Workflow

Track the seven steps as a checklist. Use the `dashboard` skill when it is
available, because this is long work with owner decisions.

### 1. Shape the idea

Settle the problem, the intended users, the smallest useful demo and explicit
non-goals. Use `product-shaping` when available, and `grill-me` to stress-test the
result; do not reimplement them. Then draft the system profile lines from
`system-profile.md`: Stage, Handles, Used by, and the access boundary, concurrent
writers, and failure and recovery.

- **Don't** take the owner's first solution as the requirement.
  Bad: "Build a calendar sync." Good: "Planners re-enter every booking twice;
  the demo shows one booking reaching the calendar."
- **Don't** fill a profile line by guessing. Mark it as a question for step 2.

### 2. Settle decisions in one round

Read [references/question-bank.md](references/question-bank.md). Pre-fill every
default from what step 1 found, then ask all questions in one round: as grill-me
dashboard cards when the dashboard is available, otherwise inline. At most six
questions may lack a sensible default. Record every answer, accepted defaults
included, as the first numbered entries of `docs/decision-log.md`.

- **Don't** ask one question at a time. Bad: twenty interruptions over a day.
  Good: one list, "accept all defaults except 4 and 9".
- **Don't** copy another project's access rules, hosting or CI runner without
  checking they fit. Bad: the last project's Google sign-in and self-hosted runner
  pasted into a customer project whose users have no Google accounts. Good: "The
  last project used X; it fits here because Y. Accept?"

### 3. Scaffold

Read [references/scaffold.md](references/scaffold.md). Start from the given
starter, otherwise from scratch with the default JPro stack. Look up current stable
versions from official sources and pin them. With Quarkus, use Jakarta EE APIs
only, at the newest spec versions the pinned Quarkus ships. List every dependency
and agent docs server for owner approval before writing build files. Write a short
`AGENTS.md` from the agentic-dev paste blocks, `docs/glossary.md`, `docs/plan.md`
with milestones whose exit criteria are observable behaviour, the
`scripts/verify.sh` entry point, and the project MCP config that gives every agent
current Quarkus and Jakarta EE docs.

- **Don't** pin versions from memory. Bad: "Quarkus 3.15, as last time." Good:
  the version quarkus.io/releases and Maven Central show today, recorded in the
  decision log with both sources and the date.
- **Don't** add a dependency the owner has not seen in the list.
- **Don't** write a Jakarta or Quarkus API from memory. Bad: a Jakarta Data
  annotation recalled from training. Good: checked in the docs server or the
  spec for the version the BOM resolves, naming the source.

### 4. Prepare GitHub

Read [references/github.md](references/github.md). Write the CI workflow that runs
`scripts/verify.sh`, the feature, chore, spike and bug issue templates, the pull
request template, `docs/merge-policy.md`, the Dependabot config, and
`scripts/github-setup.sh`.

- **Don't** run outward-facing setup yourself, even when asked. Bad: running
  `gh label create` or setting branch protection. Good: "Run
  `scripts/github-setup.sh <owner/repo>` yourself; it prints the plan first."
  Creating the repository, pushing, adding secrets and branch protection are the
  human's.

### 5. Invoke /guardrails

Hand over to `/guardrails` (`$guardrails` in Codex), as the contract below says.

- **Don't** imitate `/guardrails` when it is missing. Bad: writing a lint config
  and calling the checks done. Good: "/guardrails is not installed. Run
  `/guardrails` in the project root when it is."

### 6. Draft the first issues

Read [references/first-issues.md](references/first-issues.md). Draft a spike for each
unproven integration and one thin vertical slice. Check each against the definition
of "ready" from step 2. Create them on GitHub only after the owner approves the
drafts, and only once the repository exists.

- **Don't** treat a request to "just create the issues" as approval of drafts the
  owner has not seen. Show them first.

### 7. Stop and report

Report, then stop. Do not start on features.

1. **Set up:** the files created, grouped by purpose, and the verification run
   with its result.
2. **Decided:** each decision log entry in one line.
3. **Left for a human:** create the repository and push, run
   `scripts/github-setup.sh`, add secrets, approve or create the drafted issues,
   run `/guardrails` if it was missing, install JBang if missing, trust the
   project in Codex and approve its MCP servers in Claude Code, and every open
   question.

## The /guardrails contract

`/guardrails` is a separate skill. It owns the verify command's checks, the lint,
type and architecture checks, the proof that every
check fails when it should, and audit mode. Greenfield builds none of these.

- **Greenfield provides** `scripts/verify.sh`, the single entry point that CI and
  agents run. At hand-off it builds and runs the tests and nothing more. The CI
  workflow calls this script and nothing else.
- **Invocation:** `/guardrails` from the project root, with no argument. It reads
  the stage (`poc`, `mvp`, `pilot` or `production`) from the Stage line of the
  `AGENTS.md` system profile, which Greenfield has written by then. The stage
  decides how strict the checks are, so it is kept in one place.
- **After hand-off** `/guardrails` owns what `scripts/verify.sh` runs. Greenfield
  does not edit it again.
- **If `/guardrails` is unavailable:** stop at step 5, say so, show the exact
  invocation, and list it under "left for a human". Continue with step 6.

## Scale to the stage

| | poc | mvp | pilot, production |
| --- | --- | --- | --- |
| Questions | Those marked poc in the bank; the rest take their poc default and are recorded | All | All; backup and alerting need a real answer |
| Stack | Default, or a lighter one the owner picks in Q14 | Default | Default |
| `AGENTS.md` blocks | Profile, simplicity, verification, security, secrets | Plus context, goals, testing, domain, locked choices, production data | Same as mvp, with every floor that Handles implies |
| Docs | Decision log, plan with one demo milestone, merge policy | Plus glossary, assumptions | Same |
| GitHub | CI, PR template, setup script | Everything in step 4 | Same |
| First issues | Spikes and one slice | Same | Same |

A poc still gets the system profile, the decision log, a working
`scripts/verify.sh` and a protected `main`. Light means fewer documents, not
skipped verification.

## Verify the result

Before step 7, check and report each item:

- Every question has a decision log entry with choice, reason and rejected
  alternatives, and accepted defaults say so.
- Each pinned version has a source and a check date in the decision log.
- With Quarkus: every dependency outside Jakarta EE has a decision log entry
  saying why no Jakarta spec covers it; no `jakarta.*` version overrides the BOM;
  the decision log names, per spec in use, the BOM's version, the newest final
  version, and any milestone spec the owner was told about.
- `.mcp.json` and `.codex/config.toml` hold the approved docs servers, parse and
  hold no secret, and the report says whether each server started.
- `AGENTS.md` holds the Jakarta docs sources table.
- `scripts/verify.sh` ran and passed in the generated project, or the report says
  exactly why it could not run.
- The CI workflow calls `scripts/verify.sh`. `bash -n` passes for every generated
  script.
- `AGENTS.md` is under 200 lines, ends with the agentic-dev source line and date,
  and has no placeholder left.
- No outward-facing action ran: nothing pushed, no labels, milestones, branch
  protection, secrets or issues, unless the owner approved that specific action.
