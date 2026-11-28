# Guardrails

Stage: <poc | mvp | pilot | production, copied from AGENTS.md when these checks were set up>
Set up by /guardrails on <date>. Run every check with `scripts/verify.sh`; the
fast subset with `scripts/verify.sh --fast`.

## Checks

| Category | Tool | Catches | Why | Proven (how, date) | Exception | Baseline |
| --- | --- | --- | --- | --- | --- | --- |
| <category> | <tool and where it is configured> | <the failure it prevents> | <why this tool> | <violation, command, the failure line that names the file and rule, date> | <suppression syntax, with a reason> | <none, or count and cleanup issue> |
| Agent hook | `scripts/agent-stop-hook.sh`, `.claude/settings.json`, `.codex/hooks.json` | An agent stopping with the fast checks red | agentic-dev: run the cheap checks when the agent stops | <blocked with attempt 1 of 3 on a violation; silent after removing it; date> | Each developer trusts it once | none |

## Exceptions

An exception in the code uses the tool's own suppression syntax and carries a
reason next to it. Turning a whole check off, or changing what it covers, is a
change to this file and to the tool's configuration in the same pull request. The
merge policy sends that pull request to a human.

## Baselines

Old violations a rule tolerates until they are cleaned up. New code must pass.

<None, or one line per baselined rule: the rule, the count when set, where the
baseline file lives, and the cleanup issue.>

## Open cleanup issues

<None, or one line per drafted or created issue.>
