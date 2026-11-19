#!/usr/bin/env bash
# Deploys the landing zone in order: management groups, policy, platform subscription.
# Review every placeholder first. Run each step as a user with the right rights
# (tenant root management group access for step 1).
set -euo pipefail

PREFIX="${PREFIX:-contoso}"
LOCATION="${LOCATION:-westeurope}"
PLATFORM_SUB="${PLATFORM_SUB:?set PLATFORM_SUB to the platform subscription id}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"

echo "1/4 management groups"
az deployment tenant create \
  --location "$LOCATION" \
  --template-file "$HERE/bicep/mgmt-groups.bicep" \
  --parameters prefix="$PREFIX"

echo "2/4 move the platform subscription into the management group"
az account management-group subscription add \
  --name "${PREFIX}-management" \
  --subscription "$PLATFORM_SUB"

echo "3/4 policy baseline (report only until you switch enforcementMode)"
az deployment mg create \
  --management-group-id "$PREFIX" \
  --location "$LOCATION" \
  --template-file "$HERE/bicep/policy.bicep" \
  --parameters @"$HERE/bicep/policy.parameters.json"

echo "4/4 platform subscription"
az account set --subscription "$PLATFORM_SUB"
az deployment sub create \
  --location "$LOCATION" \
  --template-file "$HERE/bicep/main.bicep" \
  --parameters @"$HERE/bicep/main.parameters.json"
