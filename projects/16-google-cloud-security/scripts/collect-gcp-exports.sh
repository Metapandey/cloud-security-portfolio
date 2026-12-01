#!/usr/bin/env bash
# Export the read-only data the three checkers need from one Google Cloud project.
# Needs the gcloud CLI and python3. Uses only list and get calls, so the
# securityAuditReader custom role from terraform/iam.tf is enough.
#
# Usage: ./collect-gcp-exports.sh PROJECT_ID [OUTPUT_DIR]
# Writes: iam-policy.json, service-accounts.json, firewall-rules.json
set -euo pipefail

if [ "$#" -lt 1 ]; then
  echo "Usage: $0 PROJECT_ID [OUTPUT_DIR]" >&2
  exit 2
fi

project="$1"
out="${2:-./gcp-exports}"
mkdir -p "$out"

echo "Exporting IAM policy for ${project}"
gcloud projects get-iam-policy "$project" --format=json > "${out}/iam-policy.json"

echo "Exporting firewall rules"
gcloud compute firewall-rules list --project "$project" --format=json > "${out}/firewall-rules.json"

echo "Exporting service accounts and their user-managed keys"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
gcloud iam service-accounts list --project "$project" --format=json > "${tmp}/accounts.json"

python3 - "$tmp/accounts.json" "$project" "${out}/service-accounts.json" <<'PY'
import json
import subprocess
import sys

accounts_file, project, target = sys.argv[1:4]
accounts = json.load(open(accounts_file, encoding="utf-8"))
merged = []
for account in accounts:
    email = account["email"]
    result = subprocess.run(
        ["gcloud", "iam", "service-accounts", "keys", "list",
         "--iam-account", email, "--project", project, "--format=json"],
        capture_output=True, text=True, check=True)
    keys = [{"keyType": k.get("keyType"), "validAfterTime": k.get("validAfterTime")}
            for k in json.loads(result.stdout or "[]")]
    merged.append({"email": email, "disabled": account.get("disabled", False), "keys": keys})
json.dump(merged, open(target, "w", encoding="utf-8"), indent=2)
print(f"Wrote {len(merged)} service accounts to {target}")
PY

echo "Done. Run the checkers on ${out}/ with the commands in the README."
