#!/usr/bin/env bash
# Folder level access inside the gold zone. RBAC gives analysts read on the whole
# gold container. Use ACLs when different groups may only see different folders.
#
# Usage: ./set-acls.sh <storage-account> <folder> <entra-group-object-id>
# Example: ./set-acls.sh stcontosodatadevab12c finance 22222222-2222-2222-2222-222222222222
#
# Run as someone with Storage Blob Data Owner on the account. Uses Entra ID, not keys.
set -euo pipefail

if [ "$#" -ne 3 ]; then
  echo "Usage: $0 <storage-account> <folder> <entra-group-object-id>" >&2
  exit 1
fi

ACCOUNT="$1"
FOLDER="$2"
GROUP_ID="$3"
FILESYSTEM="gold"

# r-x on existing items for the group, and a default ACL so new files inherit it.
ACL="group:${GROUP_ID}:r-x,default:group:${GROUP_ID}:r-x"

az storage fs directory create \
  --account-name "$ACCOUNT" --file-system "$FILESYSTEM" --name "$FOLDER" \
  --auth-mode login >/dev/null

az storage fs access update-recursive \
  --account-name "$ACCOUNT" --file-system "$FILESYSTEM" --path "$FOLDER" \
  --acl "$ACL" --auth-mode login

echo "Granted read on ${FILESYSTEM}/${FOLDER} to group ${GROUP_ID}."
