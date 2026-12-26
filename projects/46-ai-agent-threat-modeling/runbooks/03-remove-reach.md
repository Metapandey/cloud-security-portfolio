# 3. Remove reach before adding filters

Goal: make the worst case smaller.

1. Remove tools the agent does not need. Most agents need fewer than they have.
2. Switch tools from maker credentials to end-user credentials. Tell the users first, because they will have to sign in.
3. Give every tool that reaches outside a list of allowed addresses or hosts.
4. Split an agent that needs all three: one run reads outside content and has no way out, another run acts on a short, checked result.
5. Turn off long-term memory, or keep outside content away from it.

Done when no agent has an open leak path.
