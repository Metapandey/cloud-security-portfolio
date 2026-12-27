#!/usr/bin/env bash
# Compile every Bicep file. An error fails the check, a linter warning is listed and does not.
# Run it from the repository root. Needs the bicep CLI. Nothing is deployed.
set -uo pipefail

files=$(git ls-files '*.bicep')
[ -n "$files" ] || { echo "no Bicep files found, run this from the repository root" >&2; exit 1; }
failed=0
log=$(mktemp)
trap 'rm -f "$log"' EXIT
for f in $files; do
  if bicep build "$f" --stdout > /dev/null 2> "$log"; then
    echo "ok    $f ($(grep -c 'Warning' "$log") warnings)"
  else
    failed=1
    echo "FAIL  $f"
    grep 'Error' "$log" | while IFS= read -r line; do echo "::error file=$f,title=bicep build::${line##*/}"; done
  fi
  cat "$log"
done
exit "$failed"
