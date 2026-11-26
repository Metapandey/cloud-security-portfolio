# Pipeline scanning policy

| Scan | Tool in this example | Runs on | Blocks on |
|---|---|---|---|
| Unit tests | pytest | Every PR and main | Any failure |
| SAST | Semgrep default rules | Every PR and main | ERROR severity findings |
| Dependencies and secrets in the repo | Trivy filesystem scan | Every PR and main | HIGH or CRITICAL with a fix available, any secret |
| Container image | Trivy image scan | Every PR and main | HIGH or CRITICAL with a fix available |

Swap the tools for what the organisation uses (GitHub Advanced Security for Azure DevOps, Defender for DevOps, Snyk and others). The gate is what matters: the same thresholds, in a shared template, on every repository.

## Exceptions

- Exceptions go in `.trivyignore` (or the tool's own ignore file) with the CVE ID, a comment with the reason, the owner and an expiry date.
- Changes to ignore files need a security owner review through branch policy.
- Expired entries are removed in the monthly review, and the build fails again if the finding is still there.

## Reporting

SARIF results are published as a build artifact on every run. Review the trend monthly: open HIGH and CRITICAL findings per service, time from finding to fix, and the number of active exceptions.
