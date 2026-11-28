#!/usr/bin/env bash
# Creates this project's labels and milestones and protects main.
#
# A HUMAN with admin rights on the repository runs this. Agents prepare it and
# never run it. Without --apply it only prints what it would do.
# Needs the GitHub CLI, signed in (`gh auth status`). Branch protection on a
# private repository needs a GitHub plan that offers it.
#
# Usage: scripts/github-setup.sh <owner/repo> [--apply]
set -euo pipefail

usage() {
  echo "usage: $0 <owner/repo> [--apply]" >&2
  exit 2
}

[[ $# -ge 1 && $# -le 2 ]] || usage
repo=$1
apply=false
if [[ $# -eq 2 ]]; then
  [[ $2 == --apply ]] || usage
  apply=true
fi

# name|color|description
labels=(
  "feature|1d76db|Behaviour a user or caller can observe"
  "chore|c5def5|Foundation or maintenance that enables a flow"
  "spike|fbca04|Time-boxed trial that unlocks a decision"
  "bug|d73a4a|Behaves differently from what was decided"
  "ready|0e8a16|Meets the definition of ready in docs/plan.md"
  "needs-owner|d93f0b|Waits for a decision by the owner"
  "needs-customer|d93f0b|Waits for an answer from the customer"
  "human|5319e7|A human does this, or reviews it before merge"
  "in-progress|bfdadc|Someone is working on it"
  "later|ededed|Not planned for the current milestone"
)

# title|description
milestones=(
  "M0 Foundation|<exit criteria from docs/plan.md>"
)

# A pull request and a green verify job are always required. Set this to 1 when
# docs/merge-policy.md says a human reviews every pull request. At the other
# levels an agent may merge, so human review of the listed areas is a rule for
# the people and agents who merge, not a GitHub setting.
required_approvals=0

protection='{
  "required_status_checks": { "strict": true, "contexts": ["verify"] },
  "enforce_admins": false,
  "required_pull_request_reviews": { "required_approving_review_count": '"$required_approvals"' },
  "restrictions": null,
  "allow_force_pushes": false,
  "allow_deletions": false
}'

run() {
  if $apply; then
    "$@"
  else
    printf 'would run:'
    printf ' %q' "$@"
    printf '\n'
  fi
}

for entry in "${labels[@]}"; do
  IFS='|' read -r name color description <<<"$entry"
  run gh label create "$name" --repo "$repo" --color "$color" --description "$description" --force
done

existing=""
if $apply; then
  existing=$(gh api "repos/$repo/milestones?state=all&per_page=100" --jq '.[].title')
fi
for entry in "${milestones[@]}"; do
  IFS='|' read -r title description <<<"$entry"
  if grep -Fxq -- "$title" <<<"$existing"; then
    echo "milestone exists: $title"
    continue
  fi
  run gh api "repos/$repo/milestones" -f "title=$title" -f "description=$description"
done

if $apply; then
  gh api -X PUT "repos/$repo/branches/main/protection" --input - <<<"$protection"
  echo "Done. Check the result under Settings > Branches on GitHub."
else
  echo "would PUT repos/$repo/branches/main/protection with:"
  echo "$protection"
  echo "Nothing was changed. Run again with --apply to make these changes."
fi
