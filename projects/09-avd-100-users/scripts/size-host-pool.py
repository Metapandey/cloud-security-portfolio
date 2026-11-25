#!/usr/bin/env python3
"""Estimate session host count and profile share size for a pooled host pool.

Usage: size-host-pool.py config/workload-profile.json

The users-per-vCPU values are common planning starting points, not guarantees.
Always confirm with a pilot and the load test in runbooks/go-live-validation.md.
Exit code 1 if the input is invalid.
"""
import json
import math
import sys

USERS_PER_VCPU = {"light": 6, "medium": 4, "heavy": 2, "power": 1}
SESSIONS_PER_HOST_CAP = 40  # keep failure domains small even on large VMs


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    with open(sys.argv[1], encoding="utf-8") as f:
        p = json.load(f)
    if p["workload"] not in USERS_PER_VCPU:
        print("PROBLEM: workload must be one of", ", ".join(USERS_PER_VCPU))
        return 1
    if not 0 < p["peakConcurrencyPct"] <= 100:
        print("PROBLEM: peakConcurrencyPct must be between 1 and 100")
        return 1

    concurrent = math.ceil(p["totalUsers"] * p["peakConcurrencyPct"] / 100)
    per_host = min(int(p["vmVcpu"] * USERS_PER_VCPU[p["workload"]]), SESSIONS_PER_HOST_CAP)
    hosts_for_load = math.ceil(concurrent / per_host)
    hosts = hosts_for_load + p["spareHosts"]

    profile_gib = math.ceil(p["totalUsers"] * p["profileGiBPerUser"] * (1 + p["profileGrowthPct"] / 100))
    share_gib = max(100, profile_gib)  # premium shares start at 100 GiB
    baseline_iops = 3000 + share_gib  # premium file share baseline, check current limits
    logon_iops = p["peakLogonsPerMinute"] * p["logonIopsPerUser"]

    print(f"Peak concurrent users:     {concurrent}")
    print(f"Sessions per host (max):   {per_host}")
    print(f"Hosts for load:            {hosts_for_load}")
    print(f"Hosts with {p['spareHosts']} spare:        {hosts}")
    print(f"Max session limit setting: {per_host}")
    print(f"Profile share size (GiB):  {share_gib}")
    print(f"Baseline share IOPS:       {baseline_iops}")
    print(f"Estimated logon storm IOPS:{logon_iops}")
    if logon_iops > baseline_iops * 0.7:
        print("WARNING: logon storm uses over 70 percent of baseline IOPS, stagger logons or enlarge the share")
    return 0


if __name__ == "__main__":
    sys.exit(main())
