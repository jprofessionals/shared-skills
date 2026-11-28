# JPro Shared Skills

Reusable skills and plugins for coding agents (Claude Code and Codex) from
JProfessionals, open source under the [MIT](LICENSE) license.

The source lives at [jprofessionals/shared-skills](https://github.com/jprofessionals/shared-skills).

## Catalog

| Plugin | Purpose | Start with |
| --- | --- | --- |
| [Park](plugins/park/README.md) | Pauses an agent session safely, so you can restart and pick up where you left off. | `/park`, `/park resume` |
| [Greenfield](plugins/greenfield/README.md) | Takes a new JPro project from idea to a verified scaffold, with decisions, CI and first issues ready for agents. | `/greenfield` |
| [Guardrails](plugins/guardrails/README.md) | Turns a project's rules into checks that fail, scaled to its stage and proven to work. | `/guardrails`, `/guardrails audit` |

In Codex, use `$` instead of `/`, for example `$park`.

Park moved here from `agent-skills`. Version 0.4.0 adds capability-based agent
handling, collision-safe project identity, atomic checkpoints before effects,
and retry-safe partial restoration. Explicit invocation, host-specific state
directories and validated legacy Codex lookup are preserved. Existing legacy
state is read in place; no manual migration is required.

Park 0.5.0 is a preview. Optional code adapters can inventory and settle
supported resources without a model turn; a `plan.json` records the recovery
recipe. Read the [release notes](docs/releases/park-v0.5.0.md)
and [adapter verification record](evals/park/adapters-verification.md) before relying on it.
Agent, job and integration support depends on the host's exposed tools. See
[Park's behavior and limits](plugins/park/README.md#known-limits) and the
[verification record](evals/park/verification.md) for what has been tested.

## Install from this checkout

Clone with `git clone https://github.com/jprofessionals/shared-skills.git`, then
use the absolute path to your checkout in place of `/path/to/shared-skills`.
Installation is a separate user action; editing this repository does not
install or update any agent configuration.

Claude Code:

```text
/plugin marketplace add /path/to/shared-skills
/plugin install park@jpro-shared-skills
```

Codex CLI:

```sh
codex plugin marketplace add /path/to/shared-skills
codex plugin add park@jpro-shared-skills
```

Start a new session after installation and review/trust Park's resume hook.
Invoke `/park` and `/park resume` in Claude Code, or `$park` and `$park resume`
in Codex. The hook only reminds you; restoration requires an explicit command.

Install Greenfield the same way, with `greenfield@jpro-shared-skills` in place of
`park@jpro-shared-skills`. It has no hooks.

Install Guardrails the same way, with `guardrails@jpro-shared-skills`. The plugin
itself has no hooks; the agent hook it adds lives in each project it sets up.

### Switch from the old marketplace

Replace the installed `park@jpro-agent-toolbox` with
`park@jpro-shared-skills`; avoid keeping both copies enabled. The other plugins
in the old marketplace can stay installed. For Claude Code, uninstall the old
Park plugin with `/plugin uninstall park@jpro-agent-toolbox`, then install the
new one as above. For Codex, use `codex plugin remove park@jpro-agent-toolbox`,
then add the new one as above.

With a managed Codex config, change the Park entries in the configuration's
source instead of using commands that write `config.toml`:

```toml
[marketplaces.jpro-shared-skills]
source_type = "local"
source = "/path/to/shared-skills"

[plugins."park@jpro-shared-skills"]
enabled = true
```

Remove or disable the old Park entry. Review/trust the hook under the new
plugin identity; old trust entries do not cover it. If Nix pins the old
repository, change that input to this repository and
refresh its lock before rebuilding. See [Park's limits and setup](plugins/park/README.md#known-limits)
for managed hook trust.

## Install from GitHub

Add the marketplace from GitHub, then install Park:

```text
/plugin marketplace add jprofessionals/shared-skills
/plugin install park@jpro-shared-skills
```

```sh
codex plugin marketplace add jprofessionals/shared-skills
codex plugin add park@jpro-shared-skills
```

For agents without plugin support, the skill entry point is
`plugins/park/skills/park/SKILL.md`. Installing the skill alone does not register
the reminder hook. The host-specific reminder scripts are tested for Claude Code and Codex.
Actual agent/job/role actions depend on exposed tools and require separate
live-host verification; other agents need their own host integration.

## Layout and contributing

Read [AGENTS.md](AGENTS.md) before making changes. Capabilities that need plugin
hooks use a self-contained package so either host can install it independently:

```text
.claude-plugin/marketplace.json       Claude Code catalog
.agents/plugins/marketplace.json      Codex catalog
plugins/<name>/                       Installable plugin, including its license
  .claude-plugin/plugin.json          Claude Code manifest
  .codex-plugin/plugin.json           Codex manifest
  skills/<name>/SKILL.md              Canonical skill instructions
  skills/<name>/agents/openai.yaml    Codex invocation policy, when needed
  hooks/, scripts/                   Plugin resources, when needed
tests/<name>/                        Focused script tests
evals/<name>/evals.json               Agent behavior scenarios
scripts/validate.mjs                  Marketplace and manifest checks
```

Standalone skills without plugin resources may use `skills/<name>/SKILL.md`.
Keep one canonical copy of each skill. Add new plugins to both marketplaces and
this catalog. Each plugin has its own version in both manifests; release tags
use `<plugin>-v<version>` (for example `park-v0.5.0`).

Run these checks before committing:

```sh
node scripts/validate.mjs
bash -n plugins/park/scripts/park-resume-hook.sh
python3 -B tests/park/park-state.test.py
python3 -B tests/park/park-runtime.test.py
bash tests/park/park-resume-hook.test.sh
bash -n plugins/greenfield/skills/greenfield/assets/verify.sh
bash -n plugins/greenfield/skills/greenfield/assets/github-setup.sh
bash -n plugins/guardrails/skills/guardrails/assets/agent-stop-hook.sh
bash tests/guardrails/agent-stop-hook.test.sh
git diff --check
```

[GitHub Checks](.github/workflows/checks.yml) runs marketplace validation,
syntax checks and Park's script regressions on pull requests and pushes to
`main`. Live CLI and model-driven checks remain separate. Report vulnerabilities
using the [security policy](SECURITY.md); do not post real parked-session data.

Park needs Bash and Python 3 on POSIX; Git resolves worktree identity when
available. Without Python, the hook silently skips its reminder. The checks
also need Node.js and Git (for isolated worktree fixtures). Python tests cover
identity, legacy lookup, atomic interruptions and restoration progress, including
a fixture-owned process pause/resume. Behavioral scenarios require separate
agent runs; script tests do not evaluate the full model-driven workflow.
