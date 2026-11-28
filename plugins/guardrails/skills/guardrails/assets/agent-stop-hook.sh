#!/usr/bin/env bash
# Runs the fast checks when a coding agent stops, and sends it back to fix them.
#
# Usage: scripts/agent-stop-hook.sh <claude|codex>   (hook JSON on stdin)
#
# Copied into the project by /guardrails and called from the agent's Stop hook.
# Silent when nothing changed, when scripts/verify.sh is missing, or when it has
# no --fast mode (exit 64). On failure it blocks the stop at most three times
# per session; after that it lets the agent stop and warns the human. Never
# blocks for any other reason, and always exits 0 so a broken hook cannot trap
# the agent.
set -u

case ${1:-} in claude | codex) ;; *) exit 0 ;; esac

top=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0
gitdir=$(git -C "$top" rev-parse --absolute-git-dir 2>/dev/null) || exit 0
[[ -x $top/scripts/verify.sh ]] || exit 0

input=$(cat)
session=unknown
if [[ $input =~ \"session_id\"[[:space:]]*:[[:space:]]*\"([^\"]*)\" ]]; then
  session=${BASH_REMATCH[1]//[^A-Za-z0-9_-]/_}
  session=${session:0:100}
  [[ -n $session ]] || session=unknown
fi
counter_dir="$gitdir/guardrails-hook"
counter="$counter_dir/$session.attempts"

# Nothing changed since the last commit: no checks, and a new series of attempts.
if [[ -z $(git -C "$top" status --porcelain 2>/dev/null) ]]; then
  rm -f "$counter"
  exit 0
fi

output=$(cd "$top" && ./scripts/verify.sh --fast 2>&1)
status=$?

if [[ $status -eq 0 ]]; then
  rm -f "$counter"
  exit 0
fi
[[ $status -eq 64 ]] && exit 0

attempts=0
[[ -f $counter ]] && attempts=$(<"$counter")
[[ $attempts =~ ^[0-9]+$ ]] || attempts=0
attempts=$((attempts + 1))
# Without a saved count the limit cannot hold, so never block in that case.
{ mkdir -p "$counter_dir" && printf '%s\n' "$attempts" >"$counter"; } 2>/dev/null || exit 0

# The last line verify printed usually names the failing check. Make it JSON-safe.
last=$(printf '%s\n' "$output" | grep -v '^[[:space:]]*$' | tail -n 1)
last=$(printf '%s' "$last" | tr -d '\000-\037' | tr '"\\' "'/" | cut -c 1-200)
# cut counts bytes, so drop a multibyte character it may have split.
if command -v iconv >/dev/null 2>&1; then
  last=$(printf '%s' "$last" | iconv -f UTF-8 -t UTF-8 -c 2>/dev/null)
fi

if ((attempts <= 3)); then
  printf '{"decision":"block","reason":"scripts/verify.sh --fast failed (attempt %d of 3). Run it, fix the cause, and never loosen a check to get green. Last output: %s"}\n' "$attempts" "$last"
else
  printf '{"systemMessage":"scripts/verify.sh --fast still fails after 3 attempts, so the stop hook let the agent stop. Run scripts/verify.sh --fast to see which check fails."}\n'
fi
exit 0
