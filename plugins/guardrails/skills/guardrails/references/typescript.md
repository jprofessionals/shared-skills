# TypeScript

Best practice per category, for the check plan. Names tools, never versions:
look up the current version and recommended setup in each tool's documentation
before proposing it.

## Formatting

- **Rule:** one formatter, checked in verify.
- **Tools:** Prettier is the most common and has the widest editor support.
  Biome formats and lints in one fast tool, but has fewer type-aware rules, so
  from mvp you would still need typescript-eslint. Default: Prettier.
- **Fast mode:** Prettier `--check` on changed files.
- **Exception:** `// prettier-ignore` on the next node, with a reason.

## Build and tests

- **Rule:** `tsc --noEmit` and the tests run in verify. Components are tested
  through what the user sees.
- **Tools:** Vitest with Testing Library. Query by role and text, not by test id
  or class name.

## Lint (mvp and later)

- **Rule:** type-aware lint, so rules can see types.
- **Tools:** typescript-eslint with its type-checked configuration. Rules worth
  having, each with its reason:
  - `no-explicit-any`: `any` switches the type checker off silently.
  - `no-floating-promises`: an unhandled promise loses its error.
  - `switch-exhaustiveness-check`: a new union member must be handled
    everywhere.
  - `consistent-type-assertions`: no `as` casts without a comment, because a
    cast tells the compiler to trust you.
  - `no-non-null-assertion`: `!` hides a possible null.
  - No direct `import.meta.env` outside the one config file
    (`no-restricted-syntax`). Config is parsed once at startup, with Zod or
    similar, so a missing variable fails at boot, not at first use.
  - No barrel files: no `index.ts` that re-exports a whole folder, because
    they hide dependencies and create cycles. A feature's one public file is
    named for what it offers (for example `bookings/api.ts`) and exports only
    that. dependency-cruiser enforces both.
- **Pitfall:** type-aware lint is slow on large projects. Run it on changed
  files in `--fast`, and on everything in the full verify.
- **Pitfall:** typescript-eslint supports a limited range of TypeScript
  versions and needs the compiler's JavaScript API. Check the project's
  TypeScript version against typescript-eslint's supported range. If the
  project's compiler is newer or has no JavaScript API, lint needs a separate,
  supported `typescript` package, which is a new dependency for the check plan.
- **Exception:** `// eslint-disable-next-line <rule> -- <reason>`. Make the
  reason required with the `require-description` rule from the ESLint comments
  plugin, and report unused disable comments.
- **Baseline:** recent ESLint versions can record existing violations in a
  suppressions file; check the documentation. Otherwise use observe mode. With a
  suppressions file, a fixed violation fails until the file is pruned, so prune
  it as part of the fix. Exclude the file from the formatter.

## Strict compiler mode

- **Rule:** `strict` on, plus the options that catch what `strict` does not:
  - `noUncheckedIndexedAccess`: indexing can return `undefined`.
  - `exactOptionalPropertyTypes`: optional is not the same as `undefined`.
  - `verbatimModuleSyntax`: type-only imports are written as such.
  - `noImplicitOverride`: overriding is explicit.
  - `noFallthroughCasesInSwitch`: no accidental fall-through.
- **Pitfall:** `exactOptionalPropertyTypes` is noisy with some libraries'
  types. If it blocks, record the exception rather than dropping `strict`.
- **Baseline:** the compiler has none. On existing code, add the stricter
  options per directory with a separate tsconfig, or keep them in observe mode.

## Null safety

Covered by `strict` (`strictNullChecks`), `noUncheckedIndexedAccess` and the
ban on `!`.

## Architecture and module boundaries

- **Rules:** feature folders import each other only through one public file; no
  cycles; UI components do not call the API client directly when the project has
  a data layer.
- **Tools:** dependency-cruiser checks import rules and cycles, and can record
  known violations as a baseline. eslint-plugin-boundaries does similar checks
  inside ESLint.

## Contract with the backend (pilot and production)

- **Rule:** client types are generated from the committed API spec; nobody
  writes them by hand.
- **Tools:** openapi-typescript generates types only and pairs with
  openapi-fetch, so the generated surface stays small. orval generates full
  clients and query hooks, which means more code to review. Default:
  openapi-typescript.
- **Drift check:** verify regenerates the client and fails on
  `git diff --exit-code`.

## End-to-end smoke test (pilot and production)

- **Rule:** one test of the main flow through the real backend, not mocks.
- **Tools:** Playwright. Start the backend the same way the app runs, and keep
  it to the one flow that must never break.
