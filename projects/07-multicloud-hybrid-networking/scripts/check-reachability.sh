#!/usr/bin/env bash
# Simple reachability matrix. Run it from a test host in each cloud against test
# hosts in the others. Prints one line per target. Placeholders must be replaced.
#
# Usage: check-reachability.sh targets.txt
# targets.txt has one "name ip port" per line, for example: aws-test 10.20.1.10 443
set -euo pipefail

if [[ $# -ne 1 || ! -r "$1" ]]; then
  echo "Usage: $0 targets.txt" >&2
  exit 2
fi

fail=0
while read -r name ip port; do
  [[ -z "${name:-}" || "${name:0:1}" == "#" ]] && continue
  if ping -c 3 -W 2 "$ip" >/dev/null 2>&1; then
    rtt=$(ping -c 3 -W 2 "$ip" | awk -F'/' '/^rtt|^round-trip/ {print $5" ms avg"}')
  else
    rtt="icmp blocked or down"
  fi
  if timeout 3 bash -c "</dev/tcp/${ip}/${port}" 2>/dev/null; then
    tcp="tcp ${port} open"
  else
    tcp="tcp ${port} FAILED"
    fail=1
  fi
  printf '%-14s %-15s %-22s %s\n' "$name" "$ip" "$rtt" "$tcp"
done < "$1"

exit "$fail"
