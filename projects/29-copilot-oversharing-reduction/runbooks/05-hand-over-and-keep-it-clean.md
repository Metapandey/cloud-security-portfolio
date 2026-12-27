# 5. Hand over and keep it clean

Goal: the owners and the IT team can keep the tenant clean without you.

1. Fill `templates/handover-note.md`: the ranking, the plan with what is done, the known gaps with owners, and the gate result.
2. Walk the IT lead through the three things that bring the problem back: new sites with the Everyone group, new Anyone links, and new sensitive files with no label.
3. Set up the monthly check:
   - run query Q-03 and ask the owner of every site with new Anyone links why
   - run Q-02 and label or move the files with the most users
   - run the assessment on a fresh inventory, and compare the tiers with last month
4. Decide where exceptions go. Use `templates/exception-request.md`. An exception lasts 90 days at most and never covers a site with Anyone links and sensitive items.
5. Plan the next step: label standard (project 27), DLP for Copilot (projects 28 and 30), and agent threat modeling (project 46) before anyone connects an agent.

Done when the IT lead has run one monthly check alone and every known gap has an owner.
