# 02. Move IAM to least privilege

Goal: remove public grants, Owner and Editor sprawl and service account keys without breaking a running service.

## Steps

1. **Public bindings.** For each IAM-02 finding, confirm with the data owner, then remove it.

   ```bash
   gcloud storage buckets remove-iam-policy-binding gs://BUCKET --member=allUsers --role=roles/storage.objectViewer
   ```

2. **Owner and Editor.** Use the Policy Analyzer or the IAM recommender to see which permissions each member used in the last 90 days, then replace the primitive role with the predefined or custom roles that cover them.

   ```bash
   gcloud recommender recommendations list --project PROJECT_ID --location global \
     --recommender google.iam.policy.Recommender --format json
   ```

3. **Default service accounts.** Create one service account per workload (see `terraform/iam.tf`), move workloads to it, then remove Editor from the default account. Test one workload at a time.

4. **Service account keys.** Find who uses each key (the key id shows in Cloud Audit Logs as the authentication info), move the caller to an attached service account or to workload identity federation, then disable the key for one week before deleting it.

   ```bash
   gcloud iam service-accounts keys disable KEY_ID --iam-account SA_EMAIL
   gcloud iam service-accounts keys delete KEY_ID --iam-account SA_EMAIL
   ```

5. **Groups.** Replace direct user grants (IAM-04) with group grants. Add the people to the group first, then remove the direct binding.

6. **Conditions.** For roles that people need only sometimes (instance admin, token creator), use IAM conditions with a time limit or a request approval step.

## Rollback

Every removal is a `add-iam-policy-binding` away. Keep the policy export from runbook 01 as the record of what was there. A disabled key can be enabled again; a deleted key cannot, which is why the one week gap exists.

## Done when

`gcp_iam_audit.py` exits 0, or every remaining finding has an exception in `templates/review-record.md` with an owner and an expiry.
