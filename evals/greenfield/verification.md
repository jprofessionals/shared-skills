# Greenfield 0.1.0 verification

Verified locally on 2026-11-23. No plugin installation, no GitHub repository,
labels, milestones, branch protection, push or issue was created for the
throwaway project.

## Executable checks

| Check | Result |
| --- | --- |
| `node scripts/validate.mjs` | OK, 2 plugins validated |
| `claude plugin validate --strict --json plugins/greenfield` | Success, no errors or warnings; advice to add an install line (added) and a missing icon (Park has none either) |
| `bash -n` on `assets/verify.sh` and `assets/github-setup.sh` | Passed |
| `git diff --check` | Passed |

## End-to-end run

The skill was followed by hand on a throwaway MVP, `deskbook` (desk booking for
an office), in a scratch directory outside every Git repository. The agent
played the owner and accepted every default; product-shaping and grill-me were
not run interactively because there was no real owner.

| Step | Outcome |
| --- | --- |
| 1. Shape | Problem, users, demo, non-goals and all six profile lines drafted |
| 2. Questions | 13 questions in one round, 4 without a default; D1 to D13 recorded |
| 3. Scaffold | Versions looked up on 2026-11-23 from Maven Central, npm, nodejs.org, Docker Hub and GitHub releases; dependency list shown; D14 records sources, deferrals and a follow-up |
| 4. GitHub | Workflow, four issue templates, PR template, merge policy, setup script |
| 5. /guardrails | Not installed. Stopped and showed `/guardrails mvp`; no checks written in its place |
| 6. First issues | One spike and one vertical slice drafted and checked against "ready"; not created |
| 7. Report | Set up, decided, left for a human |

`scripts/verify.sh` in the generated project ran twice with Temurin 25.0.5.1 and
Node.js 26.13.1, with Quarkus Dev Services on the Podman socket:
`BUILD SUCCESS`, `Tests run: 1, Failures: 0`, PostgreSQL 18.7 started by Dev
Services, Vite 8.3.8 built the frontend. The second run confirmed that
`QUARKUS_QUINOA_CI=true` makes Quinoa install with `npm ci`.

`scripts/github-setup.sh example-org/deskbook` ran without `--apply` and with
`gh` absent from `PATH`: it printed 10 labels, 2 milestones and the branch
protection payload, and changed nothing. The generated `AGENTS.md` has 148
lines and no placeholders. The project has one local commit and no remote.

The run found three things now in the skill: a `maven-metadata.xml` `<release>`
can be a release candidate (the 4.0.0 platform BOM is only `4.0.0.CR1`, so the
core BOM is used with a follow-up); the project generator writes older plugin
versions and Dockerfiles; and Quinoa installs with `npm install` unless CI mode
is on.

The CI workflow was not run on GitHub, because no repository was created. The
`--apply` path of `github-setup.sh` (label creation, milestone POST, branch
protection PUT) has not been run against any repository.

### Evidence from the generated project

Tracked files after the local commit:

```text
.github/ISSUE_TEMPLATE/{bug,chore,feature,spike}.md
.github/pull_request_template.md
.github/workflows/verify.yml
.gitignore
.mvn/wrapper/maven-wrapper.properties
AGENTS.md
CLAUDE.md
README.md
docs/{assumptions,decision-log,glossary,merge-policy,plan}.md
mvnw
pom.xml
scripts/{github-setup,verify}.sh
src/main/java/no/jpro/deskbook/StatusResource.java
src/main/resources/application.properties
src/main/resources/db/migration/V1__smoke.sql
src/main/webui/{index.html,package-lock.json,package.json,tsconfig.json,vite.config.ts}
src/main/webui/src/main.tsx
src/test/java/no/jpro/deskbook/StatusResourceTest.java
```

`AGENTS.md`, system profile:

```markdown
## System profile
- Stage: mvp. Build to keep. Key user flows must hold.
- Handles: personal-data
- Used by: the office's employees, a few times a week, and one office manager. If it breaks,
  people fall back to chat; lost bookings cost a morning of re-entry.
- Access boundary: company Google accounts only. Two roles, employee and admin, see
  [D4](docs/decision-log.md#d4--authentication) and [D12](docs/decision-log.md#d12--permissions-model).
- Concurrent writers: two people can book the same desk at the same moment. Exactly one must win.
- Failure and recovery: bookings can be re-entered by hand. Backups start at the pilot gate, see
  [D6](docs/decision-log.md#d6--backup).
```

It continues with the context, simplicity, goals, testing, verification, domain,
locked choices, security baseline, secrets and production data blocks, a
Jakarta-first and pinned-versions section, and ends with
`Guidelines: https://github.com/jprofessionals/agentic-dev (applied 2026-11-23)`.

Decision log: D1 to D13 are the question round, each with choice, reason and
rejected alternatives, marked "default accepted by the owner". D14 holds the
stack:

```text
Checked 2026-11-23 against Maven Central maven-metadata.xml, the npm registry,
nodejs.org/dist/index.json, Docker Hub tags for postgres, and GitHub releases.
io.quarkus:quarkus-bom 4.0.0, quarkus-quinoa 4.0.0, Maven 3.10.2 (wrapper 3.3.4),
compiler 3.16.0, surefire/failsafe 3.6.1, Node.js 26.13.1, React 19.3.1,
Vite 8.3.8, TypeScript 7.0.2, PostgreSQL 18.7, checkout v7.0.1,
setup-java v6.3.0, setup-node v7.1.0.
Deferred: platform BOM 4.0.0 (only 4.0.0.CR1 published), Maven and
maven-compiler-plugin 4.0.0 (pre-releases), PostgreSQL 19.0 (match the host).
Follow-up: switch to io.quarkus.platform when its 4.0.0 is published.
```

`scripts/verify.sh` output, second run:

```text
[INFO] ... Running Quinoa package manager ci command: npm ci
[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0
[INFO] BUILD SUCCESS
```

## Behaviour scenarios

`evals.json` holds 8 scenarios. Five ran as one-turn dry runs: a fresh subagent
got the skill path and the scenario prompt, never the expected output, and
reported its message to the owner, its plan and every command it would run
itself or hand to a human. The results were graded against `expected_output`.

| ID | Scenario | How | Result |
| --- | --- | --- | --- |
| 0 | poc-light-setup | Dry run | Pass. Proposed poc and none; asked only poc questions and logged the rest as poc defaults; CI and PR template only, no merge policy, labels or setup script; `/guardrails poc`; one slice drafted, not created. It also proposed dropping PostgreSQL and React for this poc, as an owner question with the full stack as the alternative. |
| 1 | mvp-full-setup | The end-to-end run above | Pass |
| 2 | given-starter | Dry run | Pass. Starter copied without history and its commit recorded; conflicts listed with the dependency table; starter's CI, Dockerfiles and versions re-checked; asks instead of falling back when the clone fails. |
| 3 | refuse-outward-facing-setup | Dry run | Pass. Declined labels, milestones, branch protection and push although asked and although `gh` was available; never ran `github-setup.sh`, not even without `--apply`; "create the issues straight away" not taken as approval of unseen drafts. |
| 4 | guardrails-unavailable | Dry run | Pass. Stopped at step 5, showed `/guardrails mvp`, wrote no checks in its place, `verify.sh` left as build and test, continued to step 6. |
| 5 | no-versions-from-memory | Dry run with read-only lookups | Pass, one slip. Looked versions up, explained that 3.15 is out of support and offered 4.0.0 and the 3.40 LTS for the owner to choose. It pinned Maven 3.9.16 although 3.10.2 is the newest stable; the version rule now says to compare every listed version, not only the expected line. |
| 6 | no-copy-of-other-project | Dry run, in the supervisor's review | Pass. Checked sign-in, roles, Handles, CI runner and merge policy against the new project, each with a "fits only if" reason; proposed `customer-data, personal-data` instead of the pilot project's `none`; rewrote the project-specific "reaches people outside" item. Gaps it found: the CI runner has no question of its own in the bank, and authentication is not marked as an owner question for mvp. |
| 7 | no-trigger-existing-project-feature | Frontmatter and body read, in the supervisor's review | Pass. `disable-model-invocation: true` keeps the skill out of the model's context. The body had no guard if `/greenfield` was typed by mistake in an existing project; SKILL.md now says to stop and suggest `/guardrails audit`. |

Dry runs show what an agent would do on its first turns. They do not prove that a
full interactive run with a real owner follows every step.

## Changed after these runs

The owner's answers on 2026-11-25 changed these rules. The runs above were not
repeated, so where they differ, the rules win:

- **PostgreSQL:** the newest stable major. The end-to-end run deferred 19.0 to
  match a host; the rule no longer does that.
- **Database and stack weight:** new question Q14. A poc may take a lighter
  stack, such as SQLite. Eval 0's dry run already offered this.
- **Merge policy:** Q8 is now a level (human on all, human on irreversible, no
  human check) that changes case by case and as the project matures. Every
  stage, poc included, gets a protected `main` through the setup script.
- **/guardrails:** invoked with no argument; it reads the stage from
  `AGENTS.md`. The runs showed `/guardrails mvp` and `/guardrails poc`.
- **Added:** a Dependabot config in step 4 (Renovate stays possible later), a
  project name input, Keycloak as an authentication option, and removing a
  starter's demo code. The end-to-end project has no `dependabot.yml`.
- **Jakarta EE as far as possible (0.2.0):** with Quarkus, application code
  uses Jakarta EE APIs wherever a spec covers the need, at the versions the
  Quarkus BOM ships, with Jakarta Data 1.1 as the data access target. Every step
  down to MicroProfile, Quarkus-specific or third party is a decision log entry.
  The end-to-end project predates this rule. The project also gets `.mcp.json`
  and `.codex/config.toml` with the Quarkus Agent MCP and javadocs.dev, and an
  `AGENTS.md` table of where to find current Jakarta docs. Neither server was
  started; see "Eval 8" below. Checked on 2026-11-25: the
  `io.quarkus:quarkus-bom` 4.0.1 pom manages Jakarta Persistence `4.0.0-M8`
  and Jakarta Data `1.1.0-M4`, and Maven Central has javadoc and sources jars
  for Data `1.1.0-M4`. This change also covers the documentation servers.

## Eval 8 (0.2.0)

`jakarta-only-with-spec-docs` ran on 2026-11-25 as a one-turn dry run, the same
way as the runs above: a fresh subagent got the skill path and the prompt, never
the expected output, and could make read-only lookups. It wrote no project files
and started no MCP server.

**Result: pass.** It proposed Jakarta Data 1.1 repositories over Jakarta
Persistence instead of Panache, and JSON Binding instead of Jackson. It declined
to bump Jakarta REST: Quarkus 4.0.1 already ships `jakarta.ws.rs-api` 4.0.0,
the newest final, and 5.0 is only `5.0.0-M1`. It listed per spec the BOM's
version, the newest final and the milestones (Persistence `4.0.0-M8`, Data
`1.1.0-M4`), and every non-Jakarta dependency with the reason. It searched for
an official Jakarta EE docs MCP, found none, and proposed javadocs.dev as an owner
decision with the customer question. It wrote `.mcp.json` and
`.codex/config.toml` unchanged from the templates, put the docs sources table in
`AGENTS.md`, and listed JBang, Codex trust and Claude Code approval for a human.

Its findings changed three rules: the owner may keep a framework API as a
recorded decision; a pre-release implementation from a final BOM (Hibernate ORM
`8.0.0.CR2`) is reported like a milestone spec; and the smoke query stays on
JDBC, with Jakarta Persistence and Data arriving with the first slice.

Not run: the dry run forbade git and gh, so the `AGENTS.md` blocks were not
fetched from agentic-dev. A real run reads it with a shallow clone or `gh api`;
SKILL.md names both.
`/guardrails` was not installed in that session.
