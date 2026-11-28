# Existing code: audit and upgrade

Step 5, and the audit and upgrade modes. A strict check on old code can fail
hundreds of times on day one, and then it gets switched off. The order below
avoids that: clean what can be cleaned, then let the rule hold for new code
while the rest is cleaned up on purpose.

## Audit: what is there

Before proposing anything, list what the repository already has:

- the verify entry point, if any, and what CI actually runs;
- each category in the stage table, and the tool and configuration that cover
  it today, if any;
- existing suppressions and baselines, and whether they carry a reason.

Show this next to the check plan from step 3, so the owner sees what is added
and what is kept. Keep a working check that does the job, even if it is not the
tool the language file would suggest. Do not rewrite working code.

## Per rule: clean first, then baseline

For each new rule, run it once in report mode and count the violations.

1. **Automatic fixes.** If the tool can fix them (formatting, many lint rules),
   apply the fix in a commit of its own that holds only the tool's config and
   its output, so the reviewer can check it mechanically.
2. **Small manual fixes.** If a handful remain, fix them in their own commit.
3. **Hard ones.** When the rest needs real work or design decisions, set a
   baseline:
   - use the tool's own baseline or suppression-file format, so new violations
     still fail and fixed ones drop out;
   - record the rule, the count and the baseline file in `docs/guardrails.md`;
   - draft a cleanup issue (what, where, how many, why it was deferred). Create
     it only with the owner's approval and once the repository exists.
4. **No baseline support.** If the tool cannot baseline, run it in observe mode:
   it reports in verify output but does not fail the build. Record it as
   "observe" in `docs/guardrails.md`, with the trigger for switching it on, such
   as "when the cleanup issue is closed".

The owner decides per rule between cleaning now and baselining when the count is
large. Show the count and your proposal.

## Upgrade: when the Stage goes up

Read the stage recorded in `docs/guardrails.md` and the one in `AGENTS.md`. Add
only the categories the new stage adds, and handle their violations as above.
Update the `Stage:` line in `docs/guardrails.md` last, once every new check is
proven.

If `docs/guardrails.md` records a higher stage than `AGENTS.md`, stop and ask.
Removing checks is a risk decision for a human.

## Don't

- **Don't** silence old violations one by one without a reason. Bad: 300
  `@SuppressWarnings` with no comment. Good: one baseline file, its count in
  `docs/guardrails.md`, and a cleanup issue.
- **Don't** mix a mass fix with other changes. Bad: reformatting 200 files in
  the commit that adds the lint rule. Good: the formatter run alone, then the
  rule.
- **Don't** turn a check off to get green. Bad: removing the architecture test
  because legacy code breaks it. Good: a baseline for the legacy packages, and
  the rule holding for everything new.
- **Don't** replace a working check because another tool is more fashionable.
  Bad: swapping the team's formatter for the one in the language file. Good:
  keep it, record it, and move on.
- **Don't** create cleanup issues without approval. Good: drafts in the report.
