# 1. Define the response ladder

Goal: one written answer to "what happens at each risk level", agreed before any policy exists.

1. Open `config/risk-standard.json`. The ladder is the `response_ladder` block:
   - Sign-in risk low: allow and log. Medium: require MFA. High: require MFA, and block admins.
   - User risk low: allow and log. Medium: queue for triage with no prompt. High: require MFA and a secure password change, and block admins.
2. Agree it with the security lead and the support desk lead. The desk will take the calls, so they must accept the SLAs in `triage.sla_hours`.
3. Name the break-glass group and test that no CA-22 policy targets it. Two accounts, sign-in monitored (project 18 has the design).
4. Decide the rings and who is in each. Ring 0 is the IT team, so the first failures are people who can fix them.
5. Write down what is out of scope: guests, workload identities, accounts without MFA. Each one needs its own decision.

```bash
python3 -m json.tool config/risk-standard.json > /dev/null
python3 scripts/policy_lint.py config/risk-standard.json policies
```

Done when the standard is signed off, the lint shows no findings and the desk has the callback script.
