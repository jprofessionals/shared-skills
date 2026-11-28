# Java

Best practice per category, for the check plan. Names tools, never versions:
look up the current version, the supported JDK range and the recommended setup
in each tool's documentation before proposing it. Prefer a tool the build
already has.

## Formatting

- **Rule:** one formatter, applied by the build, so diffs show only real changes.
- **Tools:** Spotless (Maven or Gradle plugin) running google-java-format or
  palantir-java-format. google-java-format is the most widely used and needs no
  choices. palantir-java-format reads better with long stream and lambda
  chains. Pick one and record why.
- **Fast mode:** Spotless `check` on changed files, or with `ratchetFrom` set to
  the main branch. `ratchetFrom` fails when that ref does not exist, as in a
  repository without a remote; fall back to a full check there.
- **Exception:** `// spotless:off` and `// spotless:on` around the block, with a
  reason on the line above. Needs `toggleOffOn` enabled.

## Build and tests

- **Rule:** `verify` runs unit and integration tests. Tests go through public
  seams: the REST endpoint with RestAssured, the database through Dev Services or
  Testcontainers, never a mock of the project's own classes.
- **Tools:** Surefire for unit tests, Failsafe or `@QuarkusTest` for integration
  tests. JUnit 5.

## Lint

- **Rule:** catch bug patterns at compile time, with few false positives.
- **Tools:** Error Prone runs inside the compiler, so it is fast and fails the
  build like a compile error. SpotBugs works on bytecode and finds other
  patterns but is slower. PMD and Checkstyle overlap with the formatter on
  style; use them only for rules nothing else covers.
- **Pitfall:** Error Prone needs JVM flags (`--add-exports`, usually in
  `.mvn/jvm.config`) and has lagged new JDK releases. Check that it supports the
  project's JDK before proposing it.
- **Exception:** `@SuppressWarnings("CheckName")` on the smallest element, with a
  `// reason` comment.
- **Observe mode:** Error Prone has no baseline. In observe mode its findings are
  warnings, and strict compiler mode turns warnings into errors. Run it in a
  separate Maven profile without `failOnWarning` until its cleanup is done.

## Strict compiler mode

- **Rule:** warnings are errors, so they cannot pile up.
- **Setup:** `-Xlint:all` and fail on warning (`failOnWarning` in the Maven
  compiler plugin). Exclude generated sources.
- **Pitfall:** framework deprecations can fail the build after an upgrade. Fix
  them or suppress them with a reason; never switch the flag off.

## Null safety

- **Rule:** nothing is null unless it says so.
- **Tools:** JSpecify annotations with `@NullMarked` in each `package-info.java`,
  checked by NullAway as an Error Prone plugin.
- **Pitfall:** field injection leaves fields null until the container sets them.
  Use constructor injection. NullAway can also lag new JDKs; check before
  proposing it.
- **Baseline:** limit NullAway to the `@NullMarked` packages, and mark packages
  one by one as they are cleaned.
- **Pitfall:** with that setting, a package without `package-info.java` is
  skipped silently. Add an ArchUnit rule or a test that every package outside
  the baseline has `@NullMarked`, and prove it.
- **Exception:** `@SuppressWarnings("NullAway")` with a reason.

## Architecture and module boundaries

- **Default rules:** package by feature; a small public API per feature, the
  rest package-private; the domain does not depend on the web (`jakarta.ws.rs`)
  or persistence layers; no cycles between packages; constructor injection only
  (no `@Inject` on fields).
- **Tools:** ArchUnit tests run with the unit tests. The compiler enforces
  package-private visibility; ArchUnit checks the rest, including that other
  features use only the classes a feature marks as its API (by name or by an
  annotation). JPMS modules are heavy with Quarkus; avoid them unless the owner
  asks.
- **Pitfalls:** a rule about a package that does not exist yet fails as "empty";
  allow empty rules (`allowEmptyShould`) until the first feature lands. The
  first `FreezingArchRule` run needs store creation allowed
  (`allowStoreCreation`); switch it off again after the store is committed.
- **Baseline:** ArchUnit's `FreezingArchRule` records today's violations and
  fails only on new ones.
- **Exception:** a narrower rule with a reason in the test, never a disabled test.

## Contract between backend and frontend (pilot and production)

- **Rule:** the API spec is generated from the code, committed, and checked for
  drift.
- **Setup:** SmallRye OpenAPI (Quarkus) can write the spec to a directory at
  build time. `verify` regenerates it and fails on `git diff --exit-code`. The
  frontend client is generated from that file (see the TypeScript file).

## Exceptions and reasons

Java has no standard tool that forces a reason next to `@SuppressWarnings`.
Write the rule in `docs/guardrails.md` and leave enforcement to review.
