#!/usr/bin/env bash
# Read-only checks after deployment.
set -euo pipefail
PREFIX="${PREFIX:-contoso}"
PLATFORM_SUB="${PLATFORM_SUB:?set PLATFORM_SUB}"

echo "== management group tree"
az account management-group show --name "$PREFIX" --expand --recurse \
  --query "children[].{name:name,children:children[].name}" -o json

echo "== policy assignments at the root group"
az policy assignment list --scope "/providers/Microsoft.Management/managementGroups/$PREFIX" \
  --query "[].{name:name,mode:enforcementMode}" -o table

echo "== Defender for Cloud plans"
az security pricing list --subscription "$PLATFORM_SUB" \
  --query "value[?pricingTier=='Standard'].name" -o tsv

echo "== Key Vault settings"
RG="rg-${PREFIX}-platform"
for kv in $(az keyvault list -g "$RG" --subscription "$PLATFORM_SUB" --query "[].name" -o tsv); do
  az keyvault show -n "$kv" --subscription "$PLATFORM_SUB" \
    --query "{name:name,purgeProtection:properties.enablePurgeProtection,publicAccess:properties.publicNetworkAccess,rbac:properties.enableRbacAuthorization}" -o json
done
