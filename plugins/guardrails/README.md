# Guardrails

Turns a project's rules into checks that fail. Agents copy what they see and
skim what they read: a paragraph in `AGENTS.md` gets skipped, a failing build
does not. Guardrails adds the checks the project's stage needs, wires them into
the one verify command and proves that each one fails when its rule is broken.

Invoke it explicitly from the project root: `/guardrails` or `/guardrails audit`
in Claude Code, `$guardrails` or `$guardrails audit` in Codex. It does not
trigger on its own.

## What it does

1. Reads the Stage from the `AGENTS.md` system profile, and stops to ask if it is
   missing.
2. Detects the languages and build tools, and loads the best-practice file for
   each (Java, Kotlin, TypeScript and JavaScript so far).
3. Proposes one check per category the stage needs, with the tool and the reason,
   and waits for the owner's approval before installing anything.
4. Wires the checks into `scripts/verify.sh`, with a fast subset under
   `scripts/verify.sh --fast`.
5. In an existing codebase, cleans old violations first and sets a baseline only
   where that is hard.
6. Proves every check bites: a deliberate violation, a clear failure, then the
   violation is removed.
7. Records every check, its proof and how to make an exception in
   `docs/guardrails.md`, and points `AGENTS.md` at it.
8. Adds an agent hook that runs the fast checks when the agent stops.
9. Reports what was added, proven, baselined and left for a human.

Run it again when the Stage goes up, for example from mvp to pilot: it adds the
checks the new stage needs.

## What it never does

- Write feature code or a sample feature.
- Paste a config file from memory or pin a version it did not look up.
- Add a check it has not seen fail, or loosen one to get a green run.
- Push, change repository settings, add secrets or create issues without approval.

## Install

```text
/plugin marketplace add jprofessionals/shared-skills
/plugin install guardrails@jpro-shared-skills
```

```sh
codex plugin marketplace add jprofessionals/shared-skills
codex plugin add guardrails@jpro-shared-skills
```

## Requirements

Git, network access to the tools' official documentation and release sources,
and the project's own build tools. The project needs a system profile with a
Stage line in `AGENTS.md`; `/greenfield` writes one. The agent hook needs Bash.

## Files

- [SKILL.md](skills/guardrails/SKILL.md): the workflow, the stage table and the
  `/greenfield` contract
- [references/](skills/guardrails/references/): check plan, proof, existing
  code, agent hook, and one best-practice file per language, each loaded only
  when needed
- [assets/](skills/guardrails/assets/): the `docs/guardrails.md` template and the
  agent stop hook
