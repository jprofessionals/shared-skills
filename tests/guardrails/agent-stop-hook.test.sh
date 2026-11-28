#!/usr/bin/env bash
# Tests the Guardrails agent stop hook against throwaway Git repositories.
set -eu
root=$(cd "$(dirname "$0")/../.." && pwd)
hook="$root/plugins/guardrails/skills/guardrails/assets/agent-stop-hook.sh"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export GUARD_TEST_MODE="$tmp/mode" GUARD_TEST_RAN="$tmp/ran"
export GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=test@example.invalid
export GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=test@example.invalid
checks=0

# A project whose fake verify script fails, passes or rejects --fast on demand.
make_repo() { # <dir> <with-verify: yes|no>
  mkdir -p "$1"
  git -C "$1" init -q
  if [[ $2 == yes ]]; then
    mkdir -p "$1/scripts"
    cat >"$1/scripts/verify.sh" <<'EOF'
#!/usr/bin/env bash
touch "$GUARD_TEST_RAN"
[[ ${1:-} == --fast ]] || exit 64
case $(cat "$GUARD_TEST_MODE") in
  pass) exit 0 ;;
  usage) exit 64 ;;
  *) echo "lint: 1 problem"; exit 1 ;;
esac
EOF
    chmod +x "$1/scripts/verify.sh"
  fi
  printf 'start\n' >"$1/README.md"
  git -C "$1" add -A
  git -C "$1" commit -qm init
}
dirty() { printf 'change %s\n' "$RANDOM" >>"$1/README.md"; }
payload() { printf '{"session_id":"%s","stop_hook_active":false}' "$1"; }
run_hook() { # <repo> <host> <session>
  (cd "$1" && payload "$3" | "$hook" "$2")
}
expect() { # <name> <actual> <expected exact>
  if [[ $2 != "$3" ]]; then
    printf 'FAIL %s\n  expected: %s\n  actual:   %s\n' "$1" "$3" "$2"
    exit 1
  fi
  checks=$((checks + 1))
}
expect_has() { # <name> <actual> <substring>
  if [[ $2 != *"$3"* ]]; then
    printf 'FAIL %s\n  expected to contain: %s\n  actual: %s\n' "$1" "$3" "$2"
    exit 1
  fi
  checks=$((checks + 1))
}
block() { printf '{"decision":"block","reason":"scripts/verify.sh --fast failed (attempt %s of 3). Run it, fix the cause, and never loosen a check to get green. Last output: lint: 1 problem"}' "$1"; }

repo="$tmp/project"
make_repo "$repo" yes

expect unknown-host "$(dirty "$repo"; echo fail >"$GUARD_TEST_MODE"; run_hook "$repo" other s0)" ""
git -C "$repo" checkout -q -- README.md

rm -f "$GUARD_TEST_RAN"
expect no-changes "$(run_hook "$repo" claude s1)" ""
expect no-changes-skips-verify "$([[ -e $GUARD_TEST_RAN ]] && echo ran || echo skipped)" skipped

bare="$tmp/no-verify"
make_repo "$bare" no
dirty "$bare"
expect no-verify-script "$(run_hook "$bare" claude s2)" ""

dirty "$repo"
echo usage >"$GUARD_TEST_MODE"
expect no-fast-mode "$(run_hook "$repo" claude s3)" ""

echo pass >"$GUARD_TEST_MODE"
expect pass "$(run_hook "$repo" claude s4)" ""
expect pass-no-counter "$([[ -e $repo/.git/guardrails-hook/s4.attempts ]] && echo present || echo absent)" absent

echo fail >"$GUARD_TEST_MODE"
expect fail-1 "$(run_hook "$repo" claude s5)" "$(block 1)"
expect fail-2 "$(run_hook "$repo" claude s5)" "$(block 2)"
expect fail-3 "$(run_hook "$repo" claude s5)" "$(block 3)"
out=$(run_hook "$repo" claude s5)
expect_has fail-4-message "$out" '"systemMessage"'
expect fail-4-no-block "$([[ $out == *'"decision"'* ]] && echo block || echo none)" none

expect pass-resets-first "$(run_hook "$repo" claude s6)" "$(block 1)"
echo pass >"$GUARD_TEST_MODE"
expect pass-resets-pass "$(run_hook "$repo" claude s6)" ""
echo fail >"$GUARD_TEST_MODE"
expect pass-resets-again "$(run_hook "$repo" claude s6)" "$(block 1)"

run_hook "$repo" claude '../../x' >/dev/null
expect session-id-traversal "$(ls "$repo/.git/guardrails-hook" | grep -c '^______x\.attempts$')" 1
expect session-id-contained "$([[ -e $repo/x.attempts || -e $repo/.git/x.attempts || -e $tmp/x.attempts ]] && echo escaped || echo contained)" contained

expect codex-host "$(run_hook "$repo" codex s7)" "$(block 1)"

# A clean tree ends the attempt series: committed work starts a new count.
run_hook "$repo" claude s8 >/dev/null
run_hook "$repo" claude s8 >/dev/null
git -C "$repo" commit -qam "work committed"
expect clean-tree-silent "$(run_hook "$repo" claude s8)" ""
expect clean-tree-resets-counter "$([[ -e $repo/.git/guardrails-hook/s8.attempts ]] && echo present || echo absent)" absent
dirty "$repo"
expect clean-tree-new-series "$(run_hook "$repo" claude s8 | grep -o 'attempt [0-9] of 3')" "attempt 1 of 3"

# The reason names the failing check: the last line verify printed, made JSON-safe.
echo 'quote "x" and \ backslash' >"$tmp/last-line"
cat >"$repo/scripts/verify.sh" <<'EOF'
#!/usr/bin/env bash
[[ ${1:-} == --fast ]] || exit 64
echo "first line"
cat "$GUARD_TEST_LAST"
exit 1
EOF
export GUARD_TEST_LAST="$tmp/last-line"
out=$(run_hook "$repo" claude s9)
expect_has reason-names-failure "$out" "Last output: quote 'x' and / backslash"
expect reason-is-valid-json "$(printf '%s' "$out" | node -e 'let s="";process.stdin.on("data",d=>s+=d).on("end",()=>{JSON.parse(s);console.log("ok")})')" ok

# A multibyte character at the 200-character cut must not leave broken UTF-8.
printf '%s→ end\n' "$(printf 'a%.0s' $(seq 1 199))" >"$tmp/last-line"
out=$(run_hook "$repo" claude s10)
expect reason-valid-utf8 "$(printf '%s' "$out" | iconv -f UTF-8 -t UTF-8 >/dev/null 2>&1 && echo valid || echo broken)" valid

# If the attempt count cannot be saved, the hook must not block at all.
rm -rf "$repo/.git/guardrails-hook"
printf 'not a directory\n' >"$repo/.git/guardrails-hook"
expect unwritable-counter-no-block "$(run_hook "$repo" claude s11)" ""
rm -f "$repo/.git/guardrails-hook"

# A very long session id still gets a working counter.
long=$(printf 'x%.0s' $(seq 1 300))
run_hook "$repo" claude "$long" >/dev/null
expect long-session-counts "$(run_hook "$repo" claude "$long" | grep -o 'attempt [0-9] of 3')" "attempt 2 of 3"

expect bash-syntax "$(bash -n "$hook" && echo ok)" ok

printf 'OK %d checks\n' "$checks"
