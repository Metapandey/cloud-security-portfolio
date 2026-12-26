# 5. Handle a PHI incident

Goal: act the same way each time when Copilot shows patient data it should not have.

1. Save the evidence first: the user, the time, the prompt and the answer. Open `templates/incident-note.md`.
2. Find what Copilot opened with `queries/Q-01-labelled-items-opened-by-copilot.kql` and `queries/Q-02-unlabelled-items-on-phi-sites.kql`.
3. Stop the cause: label the file, close the site or take the ring group out of the licence. Taking the licence away is the fastest full stop.
4. Tell the privacy officer the same day. They decide if it is a breach and which deadlines apply. This is not a decision for IT.
5. Add a test case that would have caught it, and set `phi_leaks` for the ring. The gate then holds the ring.

Done when the cause is fixed, the privacy officer made a decision, and a new case passes.
