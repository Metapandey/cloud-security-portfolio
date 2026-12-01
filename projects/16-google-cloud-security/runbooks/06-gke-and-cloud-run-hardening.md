# 06. Harden GKE and Cloud Run workloads

Goal: workloads that run with their own identity, no public path by accident, and images you trust.

## Cloud Run

1. Run each service as its own service account (`google_service_account.run`). The default compute account holds Editor in many projects and must not be used.
2. Keep ingress internal. Switch to `INGRESS_TRAFFIC_INTERNAL_LOAD_BALANCER` only with a load balancer and Cloud Armor in front, which `lb_domain` does in the Terraform.
3. Allow `roles/run.invoker` for named identities. Use `allUsers` only for a public site behind the load balancer, and set `public_invoker` to say so on purpose.
4. Send egress through the VPC (`vpc_access`) so the firewall egress rules and flow logs apply.
5. Store secrets in Secret Manager and mount them. Never put them in environment variables in the template.

## GKE Autopilot

1. Private nodes and a private control plane (`gke_private_endpoint = true`). Reach the cluster from an IAP tunnel or a build runner inside the VPC.
2. Workload Identity for any pod that calls Google APIs. No node service account keys, and no pod using the node identity.
3. Binary Authorization in enforce mode. Start with the default policy, then require attestations from your build pipeline once images are signed.
4. Network policies per namespace: default deny, then allow by label.
5. Pod Security Standards at the namespace level: `restricted` for application namespaces.
6. Posture and vulnerability scanning on (`security_posture_config`). Review the findings in Security Command Center together with the rest (runbook 04).

## Checks

```bash
gcloud run services describe NAME --region REGION --format='value(spec.template.spec.serviceAccountName,metadata.annotations."run.googleapis.com/ingress")'
gcloud container clusters describe NAME --region REGION \
  --format='value(privateClusterConfig.enablePrivateNodes,privateClusterConfig.enablePrivateEndpoint,workloadIdentityConfig.workloadPool)'
```

## Done when

No service uses a default account, no service answers from the public internet except through the load balancer, and the cluster shows private nodes and a workload pool.
