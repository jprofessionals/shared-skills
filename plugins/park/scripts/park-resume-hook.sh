#!/usr/bin/env bash
# Read-only SessionStart reminder; identity/lookup is shared with explicit Park.
case ${1:-} in codex|claude) ;; *) exit 0 ;; esac
command -v python3 >/dev/null 2>&1 || exit 0
script_dir=$(cd -- "$(dirname -- "$0")" && pwd) || exit 0
python3 -I "$script_dir/park-state.py" remind --host "$1" 2>/dev/null || true
exit 0
