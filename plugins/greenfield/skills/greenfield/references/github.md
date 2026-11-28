# GitHub setup

Step 4. Prepares everything GitHub needs as files in the project. Nothing here
touches GitHub. The human runs the one script that does.

## Files to write

| File | From | Fill in |
| --- | --- | --- |
| `.github/workflows/verify.yml` | [verify.yml](../assets/verify.yml) | Pinned action versions, JDK and Node versions |
| `.github/ISSUE_TEMPLATE/feature.md`, `chore.md`, `spike.md`, `bug.md` | [ISSUE_TEMPLATE/](../assets/ISSUE_TEMPLATE/) | Who the users are, the plan's milestone names |
| `.github/pull_request_template.md` | [pull_request_template.md](../assets/pull_request_template.md) | Nothing, unless the demo cadence changed |
| `docs/merge-policy.md` | [merge-policy.md](../assets/merge-policy.md) | The Q8 level and list, the Q9 principles, the Q10 labels |
| `scripts/github-setup.sh` | [github-setup.sh](../assets/github-setup.sh) | The Q10 labels, the plan's milestones, the Q8 review setting |
| `.github/dependabot.yml` | [dependabot.yml](../assets/dependabot.yml) | One entry per ecosystem in use; the npm directory |

A poc gets the workflow, the pull request template, the merge policy and the
setup script. Issue templates only if the owner asks.

## CI

- The workflow runs `scripts/verify.sh` and nothing else, on every push to `main`
  and every pull request. The job is named `verify`; branch protection requires
  it by that name.
- It runs on `ubuntu-latest` by default, where Quarkus Dev Services can start
  PostgreSQL from the pinned image. Use a self-hosted runner only when the owner
  chose one in Q5, and then follow that runner's own documentation for the
  database and secrets.
- Pin each action to the latest release found today. Pin the JDK and Node
  versions to the ones in the decision log.

## Dependency updates

Pinned versions go stale without an update bot. Dependabot is the default
because it is a file in the repository and needs no app installed. The decision
log records the versions at the start; after that, the merged update pull
requests are the record. Dependabot does not see the database image pinned in
`application.properties`, so that one is updated by hand.

A project may move to Renovate later: delete `dependabot.yml` and add the
Renovate config in the same pull request. Installing the Renovate app is the
human's.

## Merge policy

Write the Q8 level at the top. For "human on irreversible", write the list as
numbered areas, described by the behaviour that changes, not by file paths. Keep
the case-by-case and "changing this policy" sections: the policy is expected to
change as the project matures. Write the Q9 model choice as principles under
"Local choices", because accounts and models differ between developers.

## The setup script

Every project gets a protected `main`, at every stage and level. The script is
the recipe the human runs.

`scripts/github-setup.sh <owner/repo>` creates the labels and milestones and
protects `main` (required `verify` check, pull requests required, no force
pushes). Set `required_approvals` in it to `1` when the level is "human on all",
otherwise leave it at `0`, because the other levels let an agent merge. With
`1`, the author of a pull request cannot approve it, so agents that open pull
requests under a person's account need a second person to approve. Without
`--apply` it only prints what it would do. It never creates the repository,
pushes, or touches secrets.

The skill writes it and checks it with `bash -n`. **The skill never runs it**,
not even when the owner asks: labels, milestones and branch protection are
outward-facing and belong to the person who owns the repository. Tell the owner
the exact command and what it will change.

## Don't

- **Don't** run outward-facing commands. Bad: `gh label create`, `gh api -X PUT
  .../protection`, `gh repo create`, `git push`. Good: the script, the exact
  command for the human, and a line in "left for a human".
- **Don't** copy another project's CI runner or secrets. Bad: a self-hosted
  runner picker that needs an organisation token the new repository does not
  have. Good: `ubuntu-latest`, and the self-hosted runner offered as a Q5 option.
- **Don't** let CI run something `scripts/verify.sh` does not. Bad: an extra
  `mvn test` step in the workflow. Good: one step, `scripts/verify.sh`, so local
  and CI results mean the same thing.
- **Don't** name people or models in the merge policy. Bad: "Kari reviews
  migrations; reviews use model X." Good: "A human reviews migrations that change
  existing data; the reviewer is from another model family when available."
