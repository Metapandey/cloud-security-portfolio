#!/usr/bin/env bash
# Onboard applications to Entra ID single sign-on through Microsoft Graph.
#
#   ./deploy-apps.sh build            dry run: lists every call in order, calls nothing
#   ./deploy-apps.sh build --apply    creates everything with `az rest`
#
# The folder comes from render_apps.py. --apply is refused for a build that holds the example IDs
# (an EXAMPLE_IDS marker), when a SCIM token variable is not set, and when an application with the
# same display name already exists, so a second run never creates duplicates. Needs `az login`
# with Application.ReadWrite.All, Policy.ReadWrite.Authorization, Policy.ReadWrite.CrossTenantAccess
# and Synchronization.ReadWrite.All consent. The dry run needs nothing but Python 3.
set -euo pipefail

dir="${1:?folder of rendered files}"
mode="${2:-}"
here="$(cd "$(dirname "$0")" && pwd)"

if [[ -n "$mode" && "$mode" != "--apply" ]]; then
  echo "unknown option $mode, use --apply or nothing for a dry run" >&2
  exit 1
fi
exec python3 "$here/apply_build.py" "$dir" $mode
