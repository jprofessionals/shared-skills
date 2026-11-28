# Merge policy

Decided by <owner> on <date>, see [the decision log](decision-log.md#<anchor>).
Applies to every pull request to `main`. `main` is protected: a pull request and
a green `verify` job are required, whatever the level below.

## Level

<One of the levels from question Q8:>

- **Human on all:** a human reviews every pull request before merge.
- **Human on irreversible:** a human reviews the areas below; an agent merges the
  rest under the conditions below.
- **No human check:** an agent merges every pull request under the conditions
  below.

## A human always reviews before merge

<Only for "human on irreversible". The owner's list from Q8, one numbered area
per line, described by the behaviour that changes. The default list:>

1. Sign-in, access, roles, permissions and security settings.
2. Migrations that change or delete existing data. Migrations that only add are fine.
3. `AGENTS.md`, the decision log and this policy.
4. Secrets, CI and build setup, new dependencies, operations and hosting.
5. Anything that reaches people outside the system: e-mail, calendars, other
   integrations.

## When an agent merges

<Omit for "human on all".> All of these must hold:

1. One revert undoes it all.
2. An independent review agent has approved it.
3. A fresh gate verifier, a new session that did not build the change, has
   confirmed that what the issue asked for was built. Review checks the code;
   this checks the outcome, and it is what makes an agent merge safe.
4. CI is green on the pull request's latest commit.

The rule is about the behaviour that changes, not the files a pull request
touches. When an agent is unsure whether a pull request needs a human, it asks.

## Case by case

- Anyone, an agent included, can add the `human` label to a pull request. It then
  waits for a human, whatever the level.
- The owner can waive review for one pull request by saying so on it.

## Changing this policy

Revisit the level at each stage gate, and whenever the owner wants to. Record
each change as a new decision log entry. A change to this file is reviewed by a
human at every level.

## Local choices

Accounts and models differ between developers, so this section states
principles, not names.

- Models: <the owner's answer to Q9>.
- Labels: <the Q10 labels, and which ones an agent skips>.
- Milestones: M0 to Mn, matching [the plan](plan.md).
