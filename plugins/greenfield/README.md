# Greenfield

Starts a new JPro project from an idea. Most of the decisions a project start
needs recur every time; Greenfield prepares them as one round of questions with
defaults, then scaffolds the project and stops before features.

Invoke it explicitly: `/greenfield <idea>` in Claude Code, `$greenfield <idea>`
in Codex. It does not trigger on its own.

## What it does

1. Shapes the idea with the owner and drafts the system profile.
2. Asks the [question bank](skills/greenfield/references/question-bank.md) in one
   round and records the answers as the first decisions in `docs/decision-log.md`.
3. Scaffolds the default JPro stack (Java 25, Quarkus 4.0, Maven, PostgreSQL with
   Flyway, React and TypeScript through Quinoa) or a given starter, with versions
   looked up today and pinned. A poc may take a lighter stack, such as SQLite.
   With Quarkus, application code uses Jakarta EE APIs wherever one exists, at the newest spec
   versions Quarkus ships, and the project gets MCP config so every agent can
   read current Quarkus and Jakarta EE docs. Writes `AGENTS.md` from the
   [agentic-dev](https://github.com/jprofessionals/agentic-dev) paste blocks.
4. Writes the CI workflow, issue and pull request templates, the merge policy, a
   Dependabot config and `scripts/github-setup.sh`, which a human runs.
5. Hands over to `/guardrails`, which reads the stage from `AGENTS.md`.
6. Drafts the first issues and creates them only with the owner's approval.
7. Reports what was set up, what was decided and what is left for a human.

## What it never does

- Run outward-facing setup: creating the repository, pushing, labels, milestones,
  branch protection, secrets. It prepares the script and the commands instead.
- Pin a version from memory or copy another project's rules without checking fit.
- Build features, lint or architecture checks. Checks belong to `/guardrails`.

## Install

```text
/plugin marketplace add jprofessionals/shared-skills
/plugin install greenfield@jpro-shared-skills
```

```sh
codex plugin marketplace add jprofessionals/shared-skills
codex plugin add greenfield@jpro-shared-skills
```

## Requirements

Git and network access to the official release sources. For the default stack:
JDK 25, Node.js and a container runtime for Quarkus Dev Services. Optional:
`product-shaping`, `grill-me`, `dashboard` and `/guardrails`; `gh` for creating
approved issues; JBang for the Quarkus Agent MCP in the generated project. The
skill reports which are missing.

## Files

- [SKILL.md](skills/greenfield/SKILL.md): the workflow and the `/guardrails` contract
- [references/](skills/greenfield/references/): question bank, scaffold, GitHub
  setup and first issues, each loaded only at its step
- [assets/](skills/greenfield/assets/): templates copied into the new project
