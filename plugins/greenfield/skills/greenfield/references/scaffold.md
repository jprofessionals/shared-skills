# Scaffold

Step 3. Produces a project that builds, passes `scripts/verify.sh` and tells the
next agent how to work in it. Nothing here builds a feature.

## Start point

- **Starter given (path or git URL):** copy its tree into the target without its
  Git history, and record the source and commit in the decision log. Read its
  README and instruction files first. List every choice in it that conflicts
  with an answer from step 2: the answers win, and each conflict is resolved in
  the decision log. Keep the starter's update mechanism (for example Copier
  answers) if it has one. Remove the starter's demo features and their tests:
  agents copy whatever pattern they find. Keep a smoke path as in "Generate"
  step 4. The starter's pinned
  versions are looked up again like any other. If the starter cannot be read or cloned, say so and ask; never fall
  back to scaffolding from scratch without the owner's answer.
- **No starter:** generate the default stack below.

## Default JPro stack

Java 25, Quarkus 4.0, Maven, PostgreSQL with Flyway, React and TypeScript through
Quinoa. With Quarkus, application code uses Jakarta EE APIs wherever one exists;
see the next section.

A poc may use the lighter stack the owner chose in Q14, for example SQLite or no
React frontend. Record what it leaves out, so a later move to mvp knows what to
add.

Read the version and generation instructions from the Quarkus documentation for
the version you pin, not from memory. Quarkus 4.0 is newer than most models'
training data. Use the Quarkus Agent MCP or the official guides to check an API or
config property before using it, and say which you used.

## Jakarta EE as far as possible (Quarkus stack)

Applies whenever the project uses Quarkus, the default or a starter's. Code
written against the standard can move to another runtime, and agents and people
can rely on a published spec instead of one framework's habits.

- **A Jakarta spec covers it: use the spec.** No Quarkus-specific or third-party
  alternative. Jakarta REST, not RESTEasy-specific annotations. CDI. Jakarta
  Persistence and Jakarta Data, not Panache. Jakarta Validation. Jakarta JSON
  Binding, not Jackson annotations. `@RolesAllowed`, not a framework-specific
  check.
- **Data access: Jakarta Data 1.1.** JPro's target is Jakarta Data 1.1
  repositories over Jakarta Persistence entities. Use 1.1 as soon as the pinned
  Quarkus ships it, even as a milestone: the decision is made, so tell the owner
  only that it is not final yet and record it. If the BOM ships only 1.0, use 1.0
  and record moving to 1.1 as a follow-up.
- **No Jakarta spec covers it, or the pinned Quarkus ships no implementation of
  it: step down, and record why.** Order: MicroProfile
  (config, health, OpenAPI, REST client), then Quarkus-specific, then third party
  (Flyway, Quinoa). Each step down is one decision log entry naming the need and
  why no Jakarta spec covers it. Not a free choice: the owner sees the list in
  "Approve dependencies".
- **The owner may still choose a framework API.** Propose the Jakarta
  alternative first. If the owner keeps the framework API, record it as a
  decision with the reason and the rejected Jakarta alternative.
- **Newest spec versions the pinned Quarkus ships.** The Quarkus BOM decides
  which Jakarta spec versions the project gets. Never override a `jakarta.*`
  API version the BOM manages: mixing spec versions breaks at run time, not at
  build. For each spec the project uses, record in the decision log the version
  the BOM ships and the newest final version today. If Quarkus lags, record the
  gap; a newer spec is a reason to pick a newer Quarkus, not to override the BOM.
  A BOM can ship a milestone spec API (an `-M` version, for example Jakarta
  Persistence `4.0.0-M8` in Quarkus 4.0.1): tell the owner, because its API may
  still change before the final release, and record it. The same goes for an
  implementation a final BOM pulls in as a pre-release, for example Hibernate ORM
  `8.0.0.CR2` in Quarkus 4.0.1.
- **Check every Jakarta API before using it**, in the sources below. The specs
  can be newer than the agent's training data. Say which source you used.

## Where agents find current Jakarta EE docs

Check in this order. Copy the list into the generated `AGENTS.md`, so every agent
in the project uses it.

| Need | Source |
| --- | --- |
| Which spec versions the project has | The `jakarta.*` API versions in the pinned Quarkus BOM. This is the ground truth when sources disagree |
| The exact API at that version | The javadoc MCP (javadocs.dev, see "Agent docs servers"), or the `-javadoc.jar` and `-sources.jar` for that version on Maven Central |
| What the spec requires | The spec document for that version: [jakarta.ee/specifications](https://jakarta.ee/specifications/), then the spec, then the version page, which links the HTML or PDF spec and its javadoc. Example: [Jakarta Data 1.1](https://jakarta.ee/specifications/data/1.1/) |
| What is coming in the platform | [Jakarta EE 12](https://jakarta.ee/specifications/platform/12/) lists each component spec's target version while it is under development. The last final release is the newest version listed as final on [jakarta.ee/specifications/platform](https://jakarta.ee/specifications/platform/) |
| How Quarkus implements it | The Quarkus Agent MCP, or the Quarkus guides for the pinned version |

The spec URLs have no fixed pattern: slugs differ (`bean-validation`,
`restful-ws`) and javadoc paths differ (`data/1.1/api/apidocs/`). Follow the
links from the spec's page instead of guessing a URL.

## Look up versions

Look up every pinned version today, from the official source, and record the
source and date in the decision log. Never use a version from memory or from
another project.

| Component | Official source |
| --- | --- |
| Quarkus | [quarkus.io/releases](https://quarkus.io/releases/), then `maven-metadata.xml` for `io.quarkus.platform:quarkus-bom` and `io.quarkus:quarkus-bom` on Maven Central |
| Quarkus extensions (Quinoa and others) | `maven-metadata.xml` on Maven Central, and the extension's release notes for the Quarkus range it supports |
| Jakarta EE spec versions | Not pinned separately: the versions of the `jakarta.*` API artifacts in the pinned Quarkus BOM. Newest final Jakarta EE release from [jakarta.ee/specifications](https://jakarta.ee/specifications/), for the gap note |
| JDK | The LTS release the Quarkus version supports; Adoptium for the exact build |
| Maven, Maven Wrapper, Maven plugins | `maven-metadata.xml` on Maven Central |
| npm packages | `npm view <package> version` |
| Node.js | [nodejs.org/dist/index.json](https://nodejs.org/dist/index.json), newest LTS |
| PostgreSQL image | Docker Hub tags for `postgres`: the newest stable major at its latest minor. PostgreSQL has no separate LTS line; every major is supported for five years, so the newest major is the longest-supported one |
| GitHub Actions | Each action's latest release on GitHub |

Rules:

- **Stable only.** A metadata file's `<release>` can be a release candidate.
  Pick the newest version with no `Alpha`, `Beta`, `CR`, `RC` or `M` suffix,
  comparing every listed version, not only the line you expect: a newer minor
  line may exist. A pre-release needs the owner's approval and a decision log
  entry. A final version on Maven Central that the project's release page does
  not announce yet is usable; say so to the owner.
- **Platform lag.** Prefer the platform BOM `io.quarkus.platform:quarkus-bom`. If
  the platform release for the chosen version is not on Maven Central yet, use the
  core BOM `io.quarkus:quarkus-bom` with the same version, for both the BOM and the
  Maven plugin, and record a follow-up to switch back when the platform is
  published.
- **Compatibility.** Check that each extension supports the chosen Quarkus
  version before pinning it. If one does not, tell the owner and offer the newest
  combination that works.
- **Pin exactly.** No ranges, no `latest`, no floating tags. Commit the lock files
  (`package-lock.json`, the Maven wrapper properties).
- **Owner's version.** The owner may choose an older supported line, for example
  an LTS. Show what is current and supported today, then record the choice as a
  decision with its reason and the rejected newer version.
- **Defer on purpose.** When a newer version is skipped, for example a Quarkus
  major that a needed extension does not support yet, record it as deferred with
  the reason. Do not hold the database back for a host that is not chosen yet;
  if the chosen host later offers only an older major, decide it then.

## Approve dependencies

Before writing `pom.xml` or `package.json`, show the owner one table of every
direct dependency and build plugin: name, version, purpose, and which spec it
implements, or why no Jakarta spec covers it. Add a second table with the agent
docs servers below. Write only what the owner approved. Record the approved
lists as one decision log entry, together with the version sources.

Keep the list to what the hand-off needs: the web layer, the database driver,
Flyway, Quinoa, the test harness, and the frontend build. Everything else waits
for an issue that needs it.

## Agent docs servers

Every agent that works in the project needs current Quarkus and Jakarta EE
documentation, because both can be newer than its training data. The project
carries the MCP server configuration, so each agent gets it on checkout:
`.mcp.json` for Claude Code and `.codex/config.toml` for Codex.

| Server | Gives | Default |
| --- | --- | --- |
| Quarkus Agent MCP | Quarkus guides and extension docs for the project's Quarkus version. Needs JBang and a container runtime | Always, with Quarkus |
| [javadocs.dev](https://www.javadocs.dev/mcp) | Javadoc and sources for any Maven Central artifact at an exact version, milestones included, so the `jakarta.*` APIs the BOM ships | Proposed; the owner decides |
| Context7 | Spec prose and examples for some Jakarta specs, often behind the newest version | Only if the owner asks |

No official Jakarta EE docs MCP existed when this skill was written. At run time,
look for one first (jakarta.ee, the Eclipse EE4J and `jakartaee` GitHub
organisations) and prefer it.

javadocs.dev and Context7 are third-party hosted services: they see which
artifacts or topics the agent looks up, and what they return enters the agent's
context. The owner decides; for a customer project, ask whether the customer
allows it. Without them, agents use the Maven Central jars and the spec pages
in "Where agents find current Jakarta EE docs". The templates hold the Quarkus
Agent MCP and javadocs.dev; if the owner asks for Context7, add it the same way
with the URL `https://mcp.context7.com/mcp`.

These servers are agent tools, not build dependencies: they are not pinned,
because their job is to be current. Check at run time that each still exists and
what it covers, the same way as versions, and record the check, its date and the
chosen servers in the decision log. Never put a secret in either config file; an
optional API key, such as Context7's, stays in each developer's shell and is
listed under `env_vars` in Codex.

## Generate

1. Generate the Maven project with the Quarkus Maven plugin or CLI at the pinned
   version, with the Maven wrapper. Then check what the generator wrote, because
   generators lag: replace plugin and Maven versions with the ones you looked up,
   keep the wrapper's `distributionSha256Sum` and check it against the checksum
   Maven Central publishes, and delete generated deployment files (Dockerfiles)
   until hosting is decided.
2. Add the approved extensions and the React and TypeScript frontend under
   `src/main/webui`, built by Quinoa.
3. Pin the database image for Dev Services in `application.properties`, unless
   the database needs none, as SQLite does.
4. Add one smoke path that touches every layer: a Flyway `V1` migration, one
   status endpoint that reads from the database, one test of it, and a page that
   shows its result. This proves the build works; it is not a feature to copy.
   Write it so it already passes the checks `/guardrails` adds: put the endpoint
   in a feature package, not the root package, use constructor injection rather
   than `@Inject` on fields, and avoid non-null assertions (`!`) in TypeScript.
5. Write `scripts/verify.sh` from [the template](../assets/verify.sh): build and
   test, with the frontend installed exactly as locked. It must exit non-zero on
   any failure and need nothing but the stack's tools and a container runtime.
6. Write `.mcp.json` and `.codex/config.toml` from the templates
   ([Claude](../assets/mcp.json), [Codex](../assets/codex-config.toml)), keeping
   only the servers the owner approved. Start each server once if the tools are
   available, and report the ones that did not start. Codex reads project config
   only in trusted projects, and Claude Code asks before it starts a project
   server: list both under "left for a human", with installing JBang if it is
   missing.
7. Write a `.gitignore`, a short `README.md` with how to run the app and the
   docs servers' prerequisites (JBang and a container runtime), and `git init`
   with a first local commit. Do not add a remote and do not push.

Run `scripts/verify.sh`. If it fails, fix the cause. After three attempts, stop
and report what failed.

## Write the documents

### AGENTS.md

Build it from the agentic-dev paste blocks, following `templates/agent-block.md`
and the shape of `templates/example-agents-file.md`. For each block:

- Fetch the block's current wording from its guideline. Do not paste from this
  skill or from another project.
- Fill every placeholder from the decision log. Keep only the floor lines that
  match the Handles tags.
- Add the system profile's access boundary, concurrent writers, and failure and
  recovery lines below the three profile lines.
- Adjust paths to this project, for example the domain block's glossary path to
  `docs/glossary.md` and its assumption log to `docs/assumptions.md`.

Which blocks per stage is in the stage table in SKILL.md. Add four project lines
that the blocks do not cover: Jakarta EE APIs wherever a spec covers the need,
with Jakarta Data 1.1 for data access and every exception in the decision log;
check each Quarkus or Jakarta API before using it, never from memory, in the
sources table from "Where agents find current Jakarta EE docs"; look up and pin
versions with sources in the decision log; and how to start and drive the app.
Link `docs/plan.md`, `docs/decision-log.md` and `docs/merge-policy.md`.
End with `Guidelines: https://github.com/jprofessionals/agentic-dev (applied <date>)`.
Keep the file under 200 lines; shorter is better. Add a `CLAUDE.md` containing
only `@AGENTS.md`.

### docs/decision-log.md

From [the template](../assets/decision-log.md). The step 2 answers come first,
then the dependency and version entry from this step.

### docs/plan.md

From [the template](../assets/plan.md). The problem, users, smallest useful demo
and non-goals from step 1. Milestones M0 to Mn, each with exit criteria a person
can observe through the application, never "code written" or "tests pass". M0 is
the foundation the first slice needs. Add gates for real data, the hosting choice
and go-live where the stage needs them. List open questions with who decides.

### docs/glossary.md and docs/assumptions.md

Use the table formats in agentic-dev's `templates/docs/domain/`. Fill the
glossary with the domain terms from shaping, each with a source. Leave the
assumption log with its header and no rows. A poc gets these files only when
shaping found terms that are easy to misread.

## Don't

- **Don't** pin from memory. Bad: `<quarkus.version>3.15.1</quarkus.version>`
  because it worked last time. Good: the version the sources show today, with
  both sources and the date in the decision log.
- **Don't** pick a release candidate because it is the `<release>` in the
  metadata. Bad: platform `4.0.0.CR1`. Good: core BOM `4.0.0` final, with a
  follow-up to switch to the platform BOM once it is published.
- **Don't** trust the generator's versions. Bad: keeping the Surefire version the
  project generator wrote. Good: the version Maven Central shows today.
- **Don't** add a dependency for later. Bad: adding Hibernate, Kafka and a
  mapping library "because we will need them". Good: JDBC and Flyway for the one
  smoke query; Jakarta Persistence and Jakarta Data arrive with the first slice,
  and the rest with the issue that needs it.
- **Don't** reach for a framework API when a Jakarta spec covers the need. Bad:
  a Panache entity and Jackson `@JsonProperty`. Good: a Jakarta Persistence
  entity and JSON Binding `@JsonbProperty`.
- **Don't** override a `jakarta.*` version the Quarkus BOM manages. Bad: adding
  `jakarta.ws.rs-api` with a newer version to get a new feature. Good: the BOM's
  version, and a decision log note on the gap.
- **Don't** paste another project's `AGENTS.md`. Bad: the last project's file with
  the name changed. Good: blocks fetched from agentic-dev and filled from this
  project's decision log.
- **Don't** write lint, type or architecture checks into `scripts/verify.sh`.
  Good: build and test only, then `/guardrails`.
- **Don't** leave a placeholder in a generated file. Bad: `Used by: <who>`.
  Good: the answer, or "not decided yet: ask before building anything that
  depends on it".
