#!/usr/bin/env bash
# Preflight for moving an EL based Linux server to AlmaLinux. Read only, changes nothing.
# Usage: almalinux-preflight.sh [--os-release FILE] [--repos-dir DIR] [--skip-disk]
# Defaults read /etc/os-release and /etc/yum.repos.d on the machine it runs on.
# Exit code 1 when a blocker is found.
set -u

OS_RELEASE=/etc/os-release
REPOS_DIR=/etc/yum.repos.d
SKIP_DISK=no
while [ $# -gt 0 ]; do
  case "$1" in
    --os-release) OS_RELEASE=$2; shift 2 ;;
    --repos-dir) REPOS_DIR=$2; shift 2 ;;
    --skip-disk) SKIP_DISK=yes; shift ;;
    *) echo "Unknown option $1" >&2; exit 2 ;;
  esac
done

blockers=0; warnings=0
say() { printf '%-8s %s\n' "$1" "$2"; }
block() { say BLOCKER "$1"; blockers=$((blockers + 1)); }
warn() { say WARN "$1"; warnings=$((warnings + 1)); }

[ -r "$OS_RELEASE" ] || { echo "Cannot read $OS_RELEASE" >&2; exit 2; }
# shellcheck disable=SC1090
. "$OS_RELEASE"
major=${VERSION_ID%%.*}
echo "Source: ${PRETTY_NAME:-$ID $VERSION_ID}"
echo "----------------------------------------"

case "$ID" in
  almalinux) say INFO "Already AlmaLinux, nothing to convert. Plan a major version upgrade if needed." ;;
  centos|rhel|rocky|ol)
    if [ "$major" -ge 8 ]; then
      say INFO "Same major version conversion to AlmaLinux ${major} is possible with the almalinux-deploy script."
    else
      say INFO "AlmaLinux starts at version 8, so a version ${major} host needs a major upgrade path (ELevate), not a conversion."
    fi
    ;;
  *) block "$ID is not a supported source, rebuild instead of converting" ;;
esac

if [ "$ID" = "centos" ] && [ "$major" = "7" ]; then
  warn "CentOS 7 reached end of life on 30 June 2024: upgrade 7 to 8 with ELevate first, then 8 to 9 as a separate step, testing between them"
fi
if [ "$ID" = "centos" ] && [ "$major" -lt 7 ]; then
  block "CentOS $major is too old for an in place path, build a new server and move the data"
fi

if [ -d "$REPOS_DIR" ]; then
  third=0
  for f in "$REPOS_DIR"/*.repo; do
    [ -e "$f" ] || continue
    case "$(basename "$f")" in
      CentOS-*|almalinux*|redhat*|rocky*) ;;
      *) third=$((third + 1)); warn "third party repository file $(basename "$f"): check it supports the target and has packages for it" ;;
    esac
  done
  say INFO "$third third party repository file(s) found"
else
  warn "no repository directory at $REPOS_DIR"
fi

if [ "$SKIP_DISK" = "no" ]; then
  free_boot=$(df -Pm /boot 2>/dev/null | awk 'NR==2 {print $4}')
  free_var=$(df -Pm /var 2>/dev/null | awk 'NR==2 {print $4}')
  [ "${free_boot:-0}" -ge 300 ] || block "/boot has ${free_boot:-unknown} MB free, need 300 MB"
  [ "${free_var:-0}" -ge 5120 ] || block "/var has ${free_var:-unknown} MB free, need 5120 MB"
fi

[ "${SNAPSHOT_DONE:-no}" = "yes" ] || block "no snapshot or backup confirmed: take one, then run with SNAPSHOT_DONE=yes"

echo
echo "$blockers blocker(s), $warnings warning(s)"
[ "$blockers" -eq 0 ]
