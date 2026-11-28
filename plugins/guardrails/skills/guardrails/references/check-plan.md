# Check plan

Steps 2 to 4. Decide which checks the project gets, get the owner's approval,
then wire them into the one verify command.

## Detect the stack

Read the build files, not the README: `pom.xml` or `build.gradle(.kts)` for Java
and Kotlin, `package.json` and `tsconfig.json` for JavaScript and TypeScript,
and where each module lives (for example a frontend under `src/main/webui`). Load
the language file for each language found. A category applies once per language
that has it: a Java backend and a TypeScript frontend each get their own lint.

## Build the table

One row per category the stage needs (SKILL.md, "Checks per stage"), per
language where it differs:

| Category | Language | Tool | Why this tool | Catches | New dependency |
| --- | --- | --- | --- | --- | --- |

- **Tool:** from the language file, checked against what the project already
  uses. Prefer a tool already in the build over a new one.
- **Why this tool:** one line, for example "already in the Quarkus build" or "the
  only one with type-aware rules".
- **Catches:** the failure it prevents, in the project's words: "`any` hiding a
  wrong API shape", not "type safety".
- **New dependency:** yes or no. agentic-dev's simplicity guideline says to ask
  before adding one, and this table is where you ask.

Look up each tool's current version and recommended configuration from its
official documentation today, and name the source in the report. Never pin from
memory.

### Defaults that need a decision

- **Architecture rules on a new project.** There is only the smoke path, so
  propose this default and let the owner change it in the table: package by
  feature; a small public API per feature, the rest package-private; a domain
  that does not depend on the web or persistence layers; no cycles; constructor
  injection only.
- **Dependency vulnerability scan.** Fails only on known high or critical
  vulnerabilities that have a fixed version. Everything else is reported, so a
  poc is not blocked by findings nobody can act on.
- **Secret scan.** Always on, never bypassed, at every stage.

### Checks that do not depend on the language

- **Secret scan:** gitleaks is a single fast binary that scans the working tree
  and history. A false positive goes in its allowlist with a reason; it is never
  baselined or skipped. Read agentic-dev's `guidelines/secrets.md` for the rest
  of the secrets setup. Scanning the directory ignores `.gitignore`, so exclude
  build output and `node_modules` in its config. The history scan needs the full
  history in CI (`fetch-depth: 0` for the checkout action).
- **Dependency vulnerability scan:** OSV-Scanner reads Maven, Gradle and npm
  lock files with one tool. OWASP Dependency-Check is Maven-native but slow on
  first run. `npm audit` covers npm only. Check that the tool can fail only on
  high or critical findings with a fixed version; if it cannot, filter its JSON
  output in `scripts/verify.sh`. An ignored finding gets a reason and an expiry
  date.

### Tools outside the build

A tool that Maven, Gradle or npm does not bring along, such as a scanner binary,
must be the same version locally and in CI. Default: `scripts/verify.sh`
downloads the pinned release into a git-ignored cache folder and checks its
SHA-256 against the published checksum before running it. If a download is not
possible, `scripts/verify.sh` stops with a message that names the tool and how to
install it. Never skip the check because the tool is missing.

Wait for the owner's approval of the whole table. Install nothing before that.

## Wire into scripts/verify.sh

- `scripts/verify.sh` runs every check and exits non-zero on any failure. CI
  calls this script and nothing else.
- `scripts/verify.sh --fast` runs only the fast checks: formatting and lint,
  preferably on changed files. It must finish within the agent hook's timeout;
  measure it during the proof.
- Any other argument exits 64 with a usage line. The agent hook reads exit 64 as
  "no fast mode" and stays silent.
- Keep each tool's configuration in its own standard file, so the tool's own
  documentation applies.

If the project has no `scripts/verify.sh`, create it, and change the CI workflow
to call it. A human reviews both in the pull request.

## Don't

- **Don't** paste configuration from memory. Bad: a Spotless block recalled from
  the last project. Good: the plugin's current setup from its documentation, with
  the link in the report. Reusing a setup you looked up today, in this session,
  is fine.
- **Don't** add a tool when the build already has one that does the job. Bad: a
  second formatter next to the one the build plugin runs. Good: switch on the
  existing one's check goal.
- **Don't** add a second entry point. Bad: CI runs `npm run lint` next to
  `scripts/verify.sh`. Good: one script, the same locally and in CI.
- **Don't** put slow checks in `--fast`. Bad: integration tests in the stop hook.
  Good: formatting and lint, in seconds.
- **Don't** add checks for a later stage "while you are at it". Bad: an
  end-to-end suite in an mvp. Good: the mvp row, and a note that pilot adds it.
