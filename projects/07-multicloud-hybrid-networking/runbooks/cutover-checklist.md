# Circuit cutover checklist

Use when moving a workload's traffic from an old path (VPN or older circuit) to the new one.

1. [ ] Address plan checked, no overlap
2. [ ] New circuit shows Provisioned (Azure), available (AWS) or active attachment (Google)
3. [ ] BGP up, received and advertised prefixes match the plan
4. [ ] Test hosts reach each other over the new path, with the old path still up
5. [ ] Firewall allow rules and logging confirmed on the new path
6. [ ] Rollback step written down: shut the new neighbour so the old path wins again
7. [ ] Lower the old path's preference, wait through a business cycle, then retire it
8. [ ] Monitoring and alerts moved to the new path
