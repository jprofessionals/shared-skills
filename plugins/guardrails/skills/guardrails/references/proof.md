# Prove each check bites

Step 6. A rule that never failed is not a rule. For every check, show that it
fails on a deliberate violation, with a message an agent can act on.

## For each check

1. **Pick the smallest violation** that breaks the rule. One line where possible.
2. **Add it** in a place the check covers, not in excluded or generated code.
3. **Run only that tool**, not the full verify. Fast, and the failure is clearly
   this check's.
4. **Read the failure.** It must name the file, the rule and what is wrong. If it
   does not, say so; an unclear message is a finding. Some tools print a generic
   line first (for example "compilation failed"); record the line that names the
   file and rule, not the first line.
5. **Remove the violation** and run the tool again: it passes.
6. **Record the proof** in the check's row in `docs/guardrails.md`: the
   violation, the command, the failure line that names the file and rule, and
   the date.

When every check is proven, run the full `scripts/verify.sh` once. It must pass.
Then run `scripts/verify.sh --fast` once, and note how long it took.

## Example violations

| Category | Smallest violation |
| --- | --- |
| Formatting | One line with wrong indentation |
| Build and tests | One assertion changed to expect the wrong value. For a test runner with no tests yet, one temporary failing test file, deleted afterwards |
| Secret scan | A made-up token in a real provider's format, such as `ghp_` followed by 36 random characters. Not the scanner's documented example keys: scanners allowlist those. Run with verbose output so the failure names the file and rule |
| Dependency vulnerability scan | Point the scanner at a known vulnerable test fixture or an old version in a throwaway branch; never commit it |
| Lint | An unused variable, or `any` in TypeScript |
| Strict compiler | An unchecked cast or an implicit `any` |
| Null safety | A `null` passed to a parameter that is not nullable |
| Architecture | A domain class importing a web or persistence class, or a cycle between two throwaway packages |
| Contract | A field added to an endpoint without regenerating the spec and the client |
| End-to-end smoke | The smoke path's expected text changed on the page |

A check that cannot be made to fail is not proven. List it under "left for a
human" with what you tried, and do not claim it works.

## Don't

- **Don't** claim a check works because it is configured. Bad: "ArchUnit is set
  up." Good: "A domain class importing `jakarta.ws.rs` failed with: `Rule 'domain
  must not depend on web' was violated (1 times)`. Removed; green."
- **Don't** leave a violation behind. Bad: the fake key still in a test
  resource. Good: `git status` clean apart from the checks themselves.
- **Don't** prove every check with the full verify. Bad: ten full runs of a
  five-minute build. Good: the single tool each time, then one full run.
- **Don't** commit a real secret or a vulnerable dependency to prove a scanner.
  Good: a made-up token in a real provider's format, removed afterwards; for a
  vulnerable dependency, a throwaway branch that is deleted afterwards.
