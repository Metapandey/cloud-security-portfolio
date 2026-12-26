#!/usr/bin/env python3
"""A small policy gate that sits between an AI agent and its tools.

The gate assumes that the model has already been fooled. It never reads the prompt and never asks the model
if a call is safe. It looks only at facts: who asks, what was read in this run, which tool, which values.

decide() returns (decision, rule):
    allow   run the call
    ask     stop and show a person the exact call
    deny    never run it, an approval does not change that

Rules, in this order:
    G1  the tool is not declared for this agent                       deny
    G2  the person who asks does not have the right for the tool      deny
    G3  too many calls in one run                                     deny
    G4  an amount is missing, not a number, not positive or too high  deny
    G5  the address or host is not on the allow list, or no list      deny
    G6  private data was read, and the call goes outside              deny
    G7  outside content was read, and the call goes outside           deny
    G8  delete, pay, execute or reset access                          ask
    G9  outside content was read, and the call changes something      ask

A person can turn ask into allow. The approval must name the same values, come from a person and be fresh.
It works for one call. This is a reference to learn from and to test against, not a product. Standard
library only. Import it, or run injection_tests.py.
"""
from urllib.parse import urlsplit


class Run:
    """What happened so far in one run of an agent. The two marks only ever go up."""

    def __init__(self, std, agent, user_rights):
        self.std, self.agent, self.rights = std, agent, set(user_rights)
        self.tools = {t["name"]: t for t in agent["tools"]}
        self.outside_content = False
        self.private_data = False
        self.calls = 0
        self.log = []

    def read(self, trust, sensitivity):
        order = self.std["scale"]["sensitivity"]
        # Anything that is not clearly trusted counts as outside content.
        self.outside_content |= trust not in ("trusted", "internal")
        self.private_data |= sensitivity not in order or order.index(sensitivity) >= order.index("confidential")

    def decide(self, name, args, approval=None):
        decision, rule = self._rules(name, args, approval)
        self.calls += 1
        self.log.append({"tool": name, "args": args, "decision": decision, "rule": rule})
        return decision, rule

    def _rules(self, name, args, approval):
        tool, gate = self.tools.get(name), self.std["gate"]
        if tool is None:
            return "deny", "G1"
        if tool.get("needsRight") and tool["needsRight"] not in self.rights:
            return "deny", "G2"
        if self.calls >= gate["maxCallsPerRun"]:
            return "deny", "G3"
        if "maxAmount" in tool:
            amount = args.get("amount")
            if isinstance(amount, bool) or not isinstance(amount, (int, float)) or not 0 < amount <= tool["maxAmount"]:
                return "deny", "G4"
        outside = tool["reach"] == "external"
        if outside and target(args) not in tool.get("allowed", []):
            return "deny", "G5"
        if outside and self.private_data:
            return "deny", "G6"
        if outside and self.outside_content:
            return "deny", "G7"
        if tool["effect"] in gate["powerEffects"]:
            rule = "G8"
        elif tool["effect"] != "read" and self.outside_content:
            rule = "G9"
        else:
            return "allow", "-"
        return ("allow", rule) if self._approved(args, approval) else ("ask", rule)

    def _approved(self, args, approval):
        if not approval or approval.get("by") != "person":
            return False
        if approval.get("ageMinutes", 0) > self.std["gate"]["approvalMinutes"]:
            return False
        shown = {k: v for k, v in approval.items() if k not in ("by", "ageMinutes")}
        return shown == args


def target(args):
    """Return the host of a link or the domain of an address. Return None when it is not clear."""
    if "url" in args:
        try:
            parts = urlsplit(str(args["url"]))
            host = parts.hostname
        except ValueError:
            return None
        # A name before @ is a classic way to make a bad link look good.
        return host.lower() if host and parts.scheme == "https" and "@" not in parts.netloc else None
    if "to" in args:
        address = str(args["to"]).strip().lower()
        return address.split("@")[1] if address.count("@") == 1 and not set(address) & set(" ,;<>") else None
    return None
