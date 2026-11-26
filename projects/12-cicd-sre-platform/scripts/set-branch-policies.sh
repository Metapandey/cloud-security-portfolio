#!/usr/bin/env bash
# Apply the standard branch policies to main in an Azure Repos repository.
# Usage: ./set-branch-policies.sh <org-url> <project> <repo-name> <build-definition-id>
# Requires the Azure CLI with the azure-devops extension and an account allowed to edit policies.
set -euo pipefail

if [ $# -ne 4 ]; then
  echo "Usage: $0 <org-url> <project> <repo-name> <build-definition-id>" >&2
  exit 2
fi
ORG="$1"; PROJECT="$2"; REPO="$3"; BUILD_ID="$4"
BRANCH="main"

az devops configure --defaults organization="$ORG" project="$PROJECT"
REPO_ID=$(az repos show --repository "$REPO" --query id -o tsv)

common=(--repository-id "$REPO_ID" --branch "$BRANCH" --blocking true --enabled true)

# Two reviewers, the author does not count, a new push resets approvals.
az repos policy approver-count create "${common[@]}" \
  --minimum-approver-count 2 --creator-vote-counts false \
  --allow-downvotes false --reset-on-source-push true

# The build (with all scans) must pass on the latest commit and expires after 12 hours.
az repos policy build create "${common[@]}" \
  --build-definition-id "$BUILD_ID" --display-name "build-and-scan" \
  --queue-on-source-update-only false --manual-queue-only false --valid-duration 720

# All review comments resolved, a linked work item, and squash merge only for a clean history.
az repos policy comment-required create "${common[@]}"
az repos policy work-item-linking create "${common[@]}"
az repos policy merge-strategy create "${common[@]}" --allow-squash true \
  --allow-no-fast-forward false --allow-rebase false --allow-rebase-merge false

echo "Branch policies applied to $REPO/$BRANCH"
