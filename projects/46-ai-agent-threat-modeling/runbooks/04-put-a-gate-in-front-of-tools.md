# 4. Put a gate in front of the tools

Goal: check every call outside the model.

1. Read `scripts/tool_gate.py`. It is about a hundred lines, and the rules are at the top.
2. Decide where it runs: in your own agent code before each tool call, or as the outside threat detection service of Copilot Studio.
3. Call `read()` in the shared connector for every source, with its trust and its sensitivity.
4. Show the exact values, and any outside source, on the approval card. Send the approval back with those same values.
5. If the gate does not answer, do not run the call.

Done when no tool can be reached without a decision in the log.
