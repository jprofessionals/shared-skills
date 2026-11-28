# JavaScript

For projects without TypeScript. Most of the TypeScript file applies; this file
covers the differences. Names tools, never versions.

Moving to TypeScript is the owner's choice, not this skill's. Offer it once, in
the check plan, with the reason: most of the strict checks below need types.

## Formatting

Prettier, as in the TypeScript file.

## Build and tests

Vitest, or the runner the project already uses, with Testing Library for UI.

## Lint (mvp and later)

- **Tools:** ESLint with its recommended configuration. Rules worth adding:
  `no-unused-vars`, `eqeqeq`, `no-implicit-coercion`, and the promise rules
  (`no-floating-promises` needs types; without them, `eslint-plugin-promise`
  covers part of it).
- **Exception:** `// eslint-disable-next-line <rule> -- <reason>`, with the reason
  made required as in the TypeScript file.

## Strict compiler mode and null safety

- **Rule:** type-check the JavaScript without converting it.
- **Setup:** a `tsconfig.json` with `allowJs`, `checkJs` and `strict`, run as
  `tsc --noEmit` in verify. Types come from JSDoc comments and from libraries'
  own type definitions.
- **Pitfall:** on existing code this reports a lot. Start with `checkJs` on new
  folders only, or with `// @ts-check` per file, and record that as the
  baseline.

## Architecture and module boundaries

dependency-cruiser, as in the TypeScript file.

## Contract with the backend (pilot and production)

Generate types with openapi-typescript and use them through JSDoc
(`@type {import('./api').paths}`). Fail on drift as in the TypeScript file.
