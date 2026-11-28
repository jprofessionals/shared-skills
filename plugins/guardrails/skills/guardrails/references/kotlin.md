# Kotlin

Best practice per category, for the check plan. Names tools, never versions:
look up the current version, the supported Kotlin range and the recommended
setup in each tool's documentation before proposing it. Kotlin tools often lag
new compiler releases, so check compatibility first.

## Formatting

- **Rule:** one formatter, applied by the build.
- **Tools:** ktlint follows the official Kotlin coding conventions and is the
  most common. ktfmt is stricter and fully deterministic, like
  google-java-format. Both run through Spotless or their own Gradle and Maven
  plugins. In a mixed Java and Kotlin build, run both through Spotless so there
  is one command.
- **Exception:** `@Suppress("ktlint:standard:<rule>")` with a reason.

## Build and tests

As for Java: tests through public seams, real database through Dev Services or
Testcontainers. JUnit 5, with Kotest only if the team already uses it.

## Lint

- **Rule:** catch bug patterns and risky constructs.
- **Tools:** detekt. It has a baseline file, so it fits existing code well.
  Switch on its rule against `!!` (`UnsafeCallOnNullableType`).
- **Exception:** `@Suppress("RuleId")` on the smallest element, with a reason.

## Strict compiler mode

- **Rule:** warnings are errors.
- **Setup:** `allWarningsAsErrors` in the compiler options.
- **Pitfall:** Quarkus with Kotlin needs the all-open plugin for CDI beans;
  without it the build fails or warns in ways that look unrelated.

## Null safety

- **Rule:** the type system already does this inside Kotlin. The risk is at the
  Java boundary, where types become platform types.
- **Setup:** make the compiler treat Java nullability annotations strictly
  (`-Xjsr305=strict`, and JSpecify annotations as errors where the compiler
  supports it). Ban `!!` through detekt.
- **Exception:** a `!!` only with a comment that explains why the value cannot be
  null there.

## Architecture and module boundaries

- **Default rules:** the same as in the Java file.
- **Tools:** ArchUnit works on Kotlin bytecode. Konsist is Kotlin-specific and
  reads source, so it can check things like file names and visibility modifiers.
  `internal` visibility plus Gradle or Maven modules is the strongest boundary.
- **Baseline:** ArchUnit's `FreezingArchRule`, or Konsist's own baseline.

## Contract between backend and frontend (pilot and production)

As for Java: generate the spec at build time, commit it, and fail on drift.
