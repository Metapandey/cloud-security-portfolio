# 1. Define the standard

Goal: write down who gets what, from whom, for how long, before anything is built. The standard is the file `config/lifecycle-standard.json`. Every script reads it.

## Steps

1. List the people types. Start with three: employee, contractor, guest. For each, write the attributes that must exist before an account is created (manager, department, end date, sponsor).
2. Get a feed from HR. Agree the columns (see `data/hr-feed.sample.csv`): event, employee ID, UPN, worker type, department, new department, manager, effective date, end date. Agree who owns each column and what a correction looks like.
3. Build the package list in three layers:
   - **baseline**: what every person of that type needs on day one, assigned by rule
   - **department**: what a team needs, assigned by rule when the department attribute matches
   - **resource and sensitive**: everything else, requested, approved, time limited and reviewed
4. For every requested package write down the owner, the approval (manager, sponsor or two stages), the longest it may run, how often it is reviewed and who reviews it.
5. List pairs of packages nobody should hold together (raise a payment and approve a payment) and put them in `incompatible_with`.
6. Set the leaver clock: disable on the leave date, remove licences after a retention period, delete after a longer one. Agree these with HR and the mailbox owner.
7. Record each package in `templates/access-package-record.md`. The owner signs it.

## Done when

- every package has an owner, an approval, an expiry, a review frequency and a reviewer
- HR has agreed the feed columns and who fixes a bad record
- `python3 -m json.tool config/lifecycle-standard.json` parses, and `lifecycle_audit.py` runs against an export without an error

## Notes

- Keep packages small. A package that bundles ten things is approved without reading and reviewed with a click.
- Do not make a department package out of a role. A role changes inside a department, a department package should not.
