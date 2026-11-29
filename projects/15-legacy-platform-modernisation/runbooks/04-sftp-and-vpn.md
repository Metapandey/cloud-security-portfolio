# 04. Restore SFTP flows and the VPN path

Moved databases and servers often break the file transfers around them. Treat each transfer as a small service with an owner.

## Inventory every transfer

| Field | Example |
|---|---|
| Name and owner | Daily positions file, Finance IT |
| Direction | Pull from partner, or push to partner |
| Partner host and port | sftp.partner.example, 22 |
| Source of the job | SQL Agent step, scheduled task, script on a server |
| Schedule | Weekdays 06:00 |
| Credentials | Key or password, and where it is stored |
| Partner allow list | Our public address the partner trusts |
| Host key fingerprint | Recorded when the flow was first set up |

## Restore on the new platform

1. Recreate the job on the new instance or host with the same schedule, but keep it disabled until cutover.
2. Move the credential into your secret store (a key vault), not into the job text. Create a new key pair if the old private key cannot be moved safely, and send the partner the new public key.
3. Network path: if the partner allows only a fixed address, route the traffic through the hub firewall or a NAT gateway with a static public address and send the partner that address before the cutover. If the transfer goes over a private link, bring up the site to site VPN first (VPN gateway in the hub, matching IPsec policy on both sides, routes for the partner range) and check the tunnel with a test connection.
4. Verify the host key fingerprint against the recorded one, never accept a new one blindly.
5. Test with a harmless file in both directions where possible, and check the file arrives, is complete (size and checksum) and is picked up by the next step in the chain.
6. At cutover enable the new job and disable the old one. Never leave both active.

## Check afterwards

- The first scheduled run succeeded and someone downstream confirmed the file
- Failed login and connection errors for the transfer account are zero
- Partner allow list and the record above are updated
