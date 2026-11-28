#!/usr/bin/env bash
# Isolated installed-hook entry points; deeper recovery tests are in Python.
set -eu
repo=$(cd "$(dirname "$0")/../.." && pwd)
plugin="$repo/plugins/park"
hook="$plugin/scripts/park-resume-hook.sh"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export CODEX_HOME="$tmp/codex" CLAUDE_CONFIG_DIR="$tmp/claude"
export CODEX_THREAD_ID=codex-1 CLAUDE_CODE_SESSION_ID=claude-1
cwd="$tmp/project space æøå"
mkdir -p "$cwd"
checks=0

payload() {
  python3 -c 'import json,sys; print(json.dumps({"session_id":sys.argv[1],"cwd":sys.argv[2]}))' "$1" "$cwd"
}
expect() { # <name> <host> <expected substring or empty> <stdin>
  local name=$1 host=$2 want=$3 input=$4 out
  out=$(printf '%s' "$input" | "$hook" "$host" 2>&1)
  if [[ -z $want ]]; then
    [[ -z $out ]] || { printf 'FAIL %s: expected silence, got %s\n' "$name" "$out"; exit 1; }
  else
    [[ $out == *"$want"* ]] || { printf 'FAIL %s: expected %s, got %s\n' "$name" "$want" "$out"; exit 1; }
  fi
  checks=$((checks + 1))
}
legacy() { # <session> <repo>
  local slug=${cwd//\//-}
  mkdir -p "$CLAUDE_CONFIG_DIR/projects/$slug/park/$1"
  printf '# Park manifest\n- **Repo:** %s\n- **Parked at:** 2026-10-17T10:00:00Z\n' "$2" \
    > "$CLAUDE_CONFIG_DIR/projects/$slug/park/$1/manifest.md"
}

expect empty codex '' ''
expect malformed codex '' '{broken'
expect nonobject codex '' '[]'
expect missing-id codex '' '{}'
expect null-id codex '' '{"session_id":null}'
expect traversal codex '' "$(payload ../bad)"
expect unknown-host other '' "$(payload codex-1)"
expect no-record codex '' "$(payload codex-1)"

codex_state=$(printf '{"items":[]}' | python3 -I "$plugin/scripts/park-state.py" init --host codex --cwd "$cwd")
claude_state=$(printf '{"items":[]}' | python3 -I "$plugin/scripts/park-state.py" init --host claude --cwd "$cwd")
expect native-codex codex "$codex_state" "$(payload codex-1)"
expect native-claude claude "$claude_state" "$(payload claude-1)"
expect explicit-codex-command codex '`$park resume`' "$(payload codex-1)"
expect explicit-claude-command claude '`/park resume`' "$(payload claude-1)"
expect new-session-no-fallback codex '' "$(payload new-thread)"
expect no-cross-host-id claude '' "$(payload codex-1)"
legacy old-codex "$cwd"
expect codex-legacy-exact codex '/old-codex/manifest.md' "$(payload old-codex)"
legacy codex-1 "$cwd"
expect native-before-legacy codex "$codex_state" "$(payload codex-1)"
legacy collision "$tmp"
expect collision-warning codex '# Park records need attention' "$(payload collision)"

# Execute the actual packaged hook command on each host; only a reminder results.
for host in codex claude; do
  if [[ $host == codex ]]; then config=codex.json; sid=codex-1; state=$codex_state
  else config=hooks.json; sid=claude-1; state=$claude_state; fi
  command=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["hooks"]["SessionStart"][0]["hooks"][0]["command"])' "$plugin/hooks/$config")
  before=$(python3 -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$state")
  out=$(payload "$sid" | env PLUGIN_ROOT="$plugin" CLAUDE_PLUGIN_ROOT="$plugin" bash -c "$command")
  [[ $out == *"$state"* ]] || { printf 'FAIL configured %s hook\n' "$host"; exit 1; }
  after=$(python3 -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$state")
  [[ $before == "$after" ]] || { printf 'FAIL hook changed state\n'; exit 1; }
  checks=$((checks + 2))
done

# No parser: fail silently without changing state or falling back to another host.
mkdir "$tmp/bin"
ln -s "$(command -v bash)" "$tmp/bin/bash"
input=$(payload codex-1)
out=$(env PATH="$tmp/bin" "$hook" codex <<< "$input" 2>&1)
[[ -z $out ]] || { printf 'FAIL missing python\n'; exit 1; }
checks=$((checks + 1))
printf 'OK — %s hook checks passed\n' "$checks"
