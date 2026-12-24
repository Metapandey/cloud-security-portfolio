#!/usr/bin/env bash
# Onboards a Linux server that runs outside Azure to Azure Arc.
# Run on the server itself. Uses a service principal with the
# "Azure Connected Machine Onboarding" role only. Pass the secret through the
# environment, not on the command line, and never commit it.
set -euo pipefail

: "${ARC_SP_ID:?service principal application id}"
: "${ARC_SP_SECRET:?service principal secret}"
: "${ARC_TENANT_ID:?tenant id}"
: "${ARC_SUBSCRIPTION_ID:?subscription id}"
RESOURCE_GROUP="${RESOURCE_GROUP:-rg-contoso-arc}"
LOCATION="${LOCATION:-westeurope}"

if ! command -v azcmagent >/dev/null 2>&1; then
  echo "azcmagent is not installed. Install the Connected Machine agent first." >&2
  exit 1
fi

azcmagent connect \
  --service-principal-id "$ARC_SP_ID" \
  --service-principal-secret "$ARC_SP_SECRET" \
  --tenant-id "$ARC_TENANT_ID" \
  --subscription-id "$ARC_SUBSCRIPTION_ID" \
  --resource-group "$RESOURCE_GROUP" \
  --location "$LOCATION" \
  --tags "customer=contoso,environment=prod,owner=platform@contoso.example,cost_centre=CC-1001,application=arc-servers"

azcmagent show
