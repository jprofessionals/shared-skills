# Question bank

The decisions that recur at the start of every JPro project. Ask them all in one
round, each with a pre-filled default, so the owner can answer
"all defaults except 4 and 9".

## How to ask

1. Pre-fill each default from step 1 (shaping). Replace a generic default with a
   specific one where shaping gave you the facts.
2. Questions marked **owner** have no sensible default: the agent proposes, but
   the owner must answer. Keep these to six at most. If shaping left more open,
   settle the extra ones in shaping, not here.
3. **With the dashboard:** publish one grill-me interview with one card per
   question: `ask`, `why` (the line below), `recommendation` (the default),
   `options` with consequences, `ifUnanswered` and `freeText: true`. Mark Q8 and
   any question that grants access or reaches outside the team `irreversible`.
4. **Without it:** one numbered list in chat, each line
   `N. Question - default - why`, then wait for the answers.
5. An answer that conflicts with another, or with a floor in `system-profile.md`,
   gets a follow-up in the same round, never a silent choice.

For a poc, ask only questions marked **poc**. The others take the poc default
given here and are recorded in the decision log as "poc default".

## Recording

Each answer becomes one entry at the top of `docs/decision-log.md`, numbered from
D1, using [the decision log template](../assets/decision-log.md): choice, reason,
rejected alternatives, date and who decided. Write "default accepted" when the
owner took the default. Copy profile answers into the `AGENTS.md` system profile
and the rest where the "Goes to" column says.

## Questions

### Q1. Stage (owner, poc)

- **Default:** proposed from shaping. `poc` for a demo whose code is thrown
  away, `mvp` for a first version that may be kept. A customer project that we
  know will be delivered starts at the stage it is heading for, `pilot` or
  `production`, so it gets the full checks from the first commit.
- **Why:** it scales every other answer, from tests to review, and decides which
  checks `/guardrails` sets up. Building further on an mvp means raising the
  stage and running `/guardrails` again.
- **Goes to:** `AGENTS.md` system profile, where `/guardrails` reads it.

### Q2. Data the system handles (owner, poc)

- **Default:** `none` while only synthetic data is used, with a named trigger for
  the update: "before the first real record arrives".
- **Why:** each tag sets floors that no stage lowers. A tag costs only its floor
  line, so declare what the system really handles.
- **Goes to:** `AGENTS.md` Handles line and floors.

### Q3. Users and access (owner, poc)

- **Default:** proposed from shaping: who uses it, how often and what a failure
  costs them; the access boundary; concurrent writers; and failure and recovery.
- **Why:** these are the Used by line and the facts that decide how careful the
  agent must be. Guessing them is the expensive mistake.
- **Goes to:** `AGENTS.md` Used by, access boundary, concurrent writers, failure
  and recovery lines.

### Q4. Authentication (poc)

- **Default:** poc: none, kept off the internet or behind one shared login.
  mvp and later: the framework's OpenID Connect support with Google when the
  users have Google accounts, or with the customer's identity provider when it
  has one.
- **Why:** the security baseline says to use the framework's login and never
  write your own. Options: none, Google, Keycloak (the customer's or one we
  host), OIDC with another provider.
- **Goes to:** decision log, `AGENTS.md` security baseline.

### Q5. Hosting and deploy target (owner, poc)

- **Default:** local and CI only until the first demo; the target is decided
  before the pilot gate.
- **Why:** hosting decides backups and secrets handling, and must offer the
  database chosen in Q14, but should not block the first milestone.
- **Self-hosted:** recommend a Cloudflare Tunnel with Cloudflare Access in front.
  Read [cloudflare-tunnel.md](cloudflare-tunnel.md) for the exact API token
  permissions; the dashboard names are easy to get wrong.
- **Goes to:** decision log, `docs/plan.md` gates.

### Q6. Backup

- **Default:** until pilot: none beyond the host's own, because synthetic data
  can be recreated. From pilot: automatic daily database backup stored outside the
  host, with one restore tested before go-live.
- **Why:** the pilot posture is "never lose what users have entered", and an
  untested backup is not a backup.
- **Goes to:** decision log, `docs/plan.md` pilot gate.

### Q7. Demo cadence (poc)

- **Default:** a short demo at the end of each milestone, shown as steps or
  screenshots in the pull request that completes it.
- **Why:** the owner sees behaviour, not status reports, and cuts scope early.
- **Goes to:** `docs/plan.md`, pull request template.

### Q8. Merge policy (poc)

`main` is always protected: a pull request and a green `verify` are required,
whatever the answer here. The question is when an agent may merge its own pull
request. Pick a level:

- **Human on all:** a human reviews every pull request before merge.
- **Human on irreversible:** a human reviews the listed areas, and an agent
  merges the rest. Default list: sign-in, access and security settings;
  migrations that change or delete existing data; `AGENTS.md`, the decision log
  and the merge policy; secrets, CI, build, new dependencies and hosting; and
  anything that reaches people outside the system.
- **No human check:** an agent merges every pull request.

An agent merges only when one revert undoes the change, an independent review
agent approved it, a fresh gate verifier confirmed that what the issue asked for
was built, and CI is green on the latest commit.

- **Default:** poc: human on all, because the owner is close to the work.
  mvp and later: human on irreversible.
- **Why:** checks decide what needs a human (`verification-at-scale.md`), but
  only once they exist, so the level rises as the checks and the project mature.
  The list names the areas where a wrong merge is costly.
- **Goes to:** `docs/merge-policy.md`, labels (`human`), the review setting in
  `scripts/github-setup.sh`. Revisited at each stage gate.

### Q9. Which models implement and which review

- **Default, as principles, not names:** each developer picks from what their
  runner offers. The reviewer comes from another model family than the
  implementer when one is available, otherwise a fresh session of the same model.
  Access control and changes to existing data get a strong model at high effort.
  Confirm availability in the current runner; never silently substitute.
- **Why:** accounts and models differ between developers and change often; names
  go stale, principles do not.
- **Goes to:** `docs/merge-policy.md`, local choices section.

### Q10. Issue labels and milestones

- **Default:** type `feature`, `chore`, `spike`, `bug`; readiness `ready`,
  `needs-owner`, `needs-customer`; flow `human`, `in-progress`, `later`.
  Milestones M0 to Mn from `docs/plan.md`.
- **Why:** an agent picks only `ready` issues and skips the `needs-*` ones, so
  readiness has to be visible on the issue.
- **Goes to:** `scripts/github-setup.sh`, issue templates.

### Q11. Definition of "ready" for an issue

- **Default:** an issue is ready when it states an observable outcome, has
  acceptance criteria checkable through the application's interface, has no open
  question (or carries `needs-owner` or `needs-customer`), names what it depends
  on, names the data and access floors it touches, and fits one pull request.
- **Why:** an agent that starts on an unready issue stops halfway to ask, or
  guesses.
- **Goes to:** `docs/plan.md`, step 6 check, issue templates.

### Q12. Permissions model in the application

- **Default:** poc: anyone signed in may do everything. mvp and later: a small
  fixed set of roles in code, checked on the server for every request with Jakarta
  `@RolesAllowed`. Roles administered in the application only if the owner asks.
- **Why:** access checked only in the UI is open to anyone who calls the API, and
  configurable roles are a feature with its own cost.
- **Goes to:** decision log, `AGENTS.md` access boundary.

### Q13. Base starter (poc)

- **Default:** none. Scaffold from scratch with the default stack.
- **Why:** a starter saves time only when its choices fit this project. Give a
  local path or a git URL to use one.
- **Goes to:** decision log, step 3.

### Q14. Database and stack weight (poc)

- **Default:** the default JPro stack with PostgreSQL at its newest stable major.
  poc: propose a lighter stack when the code is thrown away, for example SQLite
  instead of PostgreSQL, or no React frontend when one server-rendered page is
  enough. The owner chooses. Check at run time that the chosen Quarkus version
  and Flyway support the lighter choice; if not, say so and offer the default.
- **Why:** the database decides the driver, the migrations, Dev Services and what
  the host must offer. A poc pays for weight it never uses; an mvp that switches
  later pays twice.
- **Goes to:** decision log, step 3.

## Don't

- **Don't** ask a question shaping already answered. Pre-fill it and let the
  owner confirm. Bad: "Who are the users?" after the owner described them.
  Good: "Users: 2 planners daily, 50 freelancers read-only. Correct?"
- **Don't** give a default without the reason. Bad: "Auth: Google." Good:
  "Auth: Google, because all users already have Google accounts and we must not
  write our own login."
- **Don't** treat silence as an answer for an **owner** question. Ask again or
  record it as open and say what is blocked.
- **Don't** put model or account names in the policy. Bad: "Implementer: model X
  on account Y." Good: "Reviewer from another model family when available."
