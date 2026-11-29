# Shared agent skills

This repository holds reusable skills for coding agents. Park is the first shared capability; it includes plugin hooks and focused checks.

## Working principles

- Don't assume. Don't hide confusion. Surface tradeoffs.
- Write the minimum code or instructions that solve the problem.
- Touch only what the task requires. Clean up only your own changes.
- Define success criteria before changing files and verify them before finishing.

## Repository layout

Standalone skills live under `skills/<skill-name>/`, with `SKILL.md` as the
entry point. Capabilities that need plugin hooks, such as Park, live under
`plugins/<plugin-name>/skills/<skill-name>/SKILL.md`; keep the manifests, hooks
and scripts inside the owning plugin so installs are self-contained. Use
lowercase, hyphen-separated directory names and one canonical copy per skill.
Keep references and assets inside the owning skill, and add them only when needed.
List every plugin in both marketplace files and the README catalog.

Each `SKILL.md` must start with YAML frontmatter containing `name` and
`description`. Match the name to the directory name. Explain when to use the
skill, the required inputs, the workflow, and how to verify the result.

## Authoring guidance

- Keep instructions concise, actionable, and scoped to one reusable capability.
- Prefer relative paths within a skill. Avoid machine-specific paths and secrets.
- State required tools and dependencies; do not imply they are always available.
- Make external writes, destructive actions, and required authorization explicit.
- Update the README skill catalog when adding, renaming, or removing a skill.
- Do not install skills into an agent's configuration as a side effect of editing
  this repository unless the user requests installation.

## Verification

For documentation changes, review the rendered structure, confirm referenced
files exist, and run `git diff --check`. For a new or changed skill, also check
its frontmatter and exercise the affected workflow when the required environment
is available. For scripts, run the relevant syntax checks and focused tests.
Report checks performed and any validation that could not be completed.

Run `node scripts/validate.mjs` for marketplace and plugin consistency. For
Park, run `bash -n plugins/park/scripts/park-resume-hook.sh` and
`bash tests/park/park-resume-hook.test.sh` and
`python3 -B tests/park/park-state.test.py` and
`python3 -B tests/park/park-runtime.test.py`. Agent behavior scenarios live in
`evals/park/evals.json`; shell tests do not execute these scenarios. For
Greenfield, run `bash -n` on the scripts in
`plugins/greenfield/skills/greenfield/assets/`; its scenarios live in
`evals/greenfield/evals.json`. For Guardrails, run
`bash -n plugins/guardrails/skills/guardrails/assets/agent-stop-hook.sh` and
`bash tests/guardrails/agent-stop-hook.test.sh`; its scenarios live in
`evals/guardrails/evals.json`.
Add tooling only when a concrete skill needs it.

## Replies

End completed replies with a timestamp on its own final line:
`Completed: YYYY-MM-DD HH24:mm z`. Use the actual completion time and the user's
timezone when known. Keep this timestamp outside files and other drafted artifacts.
