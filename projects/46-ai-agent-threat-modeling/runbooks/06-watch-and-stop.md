# 6. Watch it, and know how to stop it

Goal: see trouble early and act in minutes.

1. Run `queries/Q-02-prompt-attack-signals-by-agent.kql` and `queries/Q-03-agent-activity-spikes.kql` every day, or make them alerts.
2. Write down who can switch each agent off and how. Practise it once.
3. When something is wrong: stop the agent first, then save the log, then look at what it read and what it called. Use `templates/agent-incident-note.md`.
4. Change every credential the agent could use.
5. Each quarter, run `queries/Q-05-published-agents-nobody-uses.kql`, model every agent again and fill in `templates/quarterly-review.md`.

Done when the off switch was practised, and the quarterly review is in the calendar.
