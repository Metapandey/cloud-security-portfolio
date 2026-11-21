# BGP route policy

The three clouds do not pass routes to each other. Azure ExpressRoute, AWS Direct Connect and Google Cloud Interconnect each only exchange routes with the router at the other end of the link. For Azure to reach AWS, a router that connects to both must learn each side and advertise it to the other. This build uses a colocation router for that (`router/frr-transit.conf`). Providers that offer a virtual cross connect service can do the same job. The router is the part you choose to suit your provider, so the file is a policy example.

## Rules

| Rule | Where | Why |
|---|---|---|
| Accept only the ranges the neighbour owns | Inbound prefix list per cloud | Stops a mistake or a leak in one cloud from changing routing in the others |
| Never accept a default route from a cloud | Inbound prefix list | Internet traffic should not take a cloud path by accident |
| Advertise each cloud only the other sites' ranges | Outbound prefix list | A cloud learns how to reach everything else and nothing extra |
| Maximum prefix limit with a warning threshold | Per neighbour | A session shuts down before a runaway table fills the router |
| Primary circuit local preference 200, secondary 100 | Azure inbound route maps | Predictable path while both are up, automatic switch on failure |
| BGP timers 10 and 30 seconds (BFD where the provider supports it) | Per peer group | Faster detection than the default hold time |
| MD5 keys per session, stored in a secret store | Per peer group | Basic protection against session hijack |
| Summarise before advertising | Address plan | Keeps within provider route limits |

## Asymmetric paths

If traffic leaves a cloud by one path and returns by another, stateful firewalls drop it. Keep local preference and AS path settings the same in both directions, and keep inspection on the same path. Check with the flow queries in `queries/`.

## Change process

1. Edit the prefix list in the repo and open a review.
2. Apply on the secondary path first and check the received and advertised route counts.
3. Apply on the primary path in a change window.
4. Record the before and after route tables in the change ticket.
