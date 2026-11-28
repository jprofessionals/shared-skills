# First issues

Step 6. Drafts the issues that start the work. The drafts are shown to the owner
and created only after the owner approves them.

## What to draft

1. **One spike per unproven integration.** Anything the plan depends on that
   nobody has seen working in this setting: an external API, the identity
   provider, an import from an existing system, the hosting platform. Each spike
   names the decision it unlocks and the milestone that waits for it. Use the
   spike template.
2. **One thin vertical slice.** The smallest observable behaviour from the demo
   in step 1, through screen, API and database. It is the first feature issue
   and, once merged, the pattern later features copy, so it is held to every
   check `/guardrails` set up.

Nothing else. More issues come from the plan once the first slice has landed.

## Check each draft against "ready"

First challenge each draft with agentic-dev's `templates/challenge-the-task.md`:
restate it as a goal, list the questions the project's rules would make an agent
stop for, and look for a smaller change. Then use the definition the owner chose
in Q11. For each draft, list each criterion as
met or not met. A draft that is not ready gets `needs-owner` or `needs-customer`
and the open question in its body, or is reworked until it is ready.

## Present and create

Show the drafts as a numbered list: title, labels, milestone, what it delivers,
what blocks it, and the ready check. Wait for the owner's approval of the drafts
themselves.

After approval, create them only if the repository exists and the labels and
milestones from `scripts/github-setup.sh` are in place. Create blockers first so
later issues can refer to them. If the repository does not exist yet, keep the
approved drafts in the report under "left for a human".

## Don't

- **Don't** create issues before the owner has seen the drafts. Bad: "You said
  create the issues, so I created eight." Good: "Here are three drafts. Create
  them?"
- **Don't** draft a horizontal layer. Bad: "Set up the database schema for all
  entities." Good: "A planner adds a booking and sees it in the week view."
- **Don't** write acceptance criteria about code. Bad: "BookingService has unit
  tests." Good: "Adding a booking for a time already taken shows the conflict and
  saves nothing."
- **Don't** hide an open question in a ready issue. Bad: a slice that assumes
  the customer's calendar allows guests. Good: a spike that finds out first, and
  the slice labelled `needs-owner` until it does.
