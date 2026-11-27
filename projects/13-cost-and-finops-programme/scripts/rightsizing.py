#!/usr/bin/env python3
"""Turn a resource inventory into a ranked savings list.

Usage:
  pip install pyyaml
  python3 scripts/rightsizing.py data/resources.sample.csv config/vm-sizes.json config/finops-rules.yaml [--csv out.csv]

Steps are applied to each VM in a fixed order so savings are never counted twice:
  1. right-size (low CPU and memory peaks), 2. Azure Hybrid Benefit, 3. non-production schedule,
  4. reservation for steady production compute.
Unattached disks, public IPs, old snapshots and empty plans are listed as deletions.
Prices come from vm-sizes.json and are illustrative. Nothing is changed in any environment.
"""
import csv
import json
import sys
from collections import defaultdict

import yaml


def parts(sizes, licence_per_vcpu, size, os_name, hybrid, uptime):
    """Return (compute, licence) monthly cost for a VM."""
    s = sizes[size]
    compute = s["month"] * uptime / 100
    licence = 0.0
    if os_name == "windows" and hybrid != "yes":
        licence = licence_per_vcpu * s["vcpu"] * uptime / 100
    return compute, licence


def pick_smaller(sizes, current, cpu, mem, rules):
    cur = sizes[current]
    best = None
    for name, s in sizes.items():
        if name == current or s["month"] >= cur["month"]:
            continue
        if rules["same_family_only"] and s["family"] != cur["family"]:
            continue
        new_cpu = cpu * cur["vcpu"] / s["vcpu"]
        new_mem = mem * cur["memory_gb"] / s["memory_gb"]
        if new_cpu <= rules["target_cpu_p95"] and new_mem <= rules["target_memory_p95"]:
            if best is None or s["month"] < sizes[best]["month"]:
                best = name
    return best


def main(argv):
    csv_out = None
    if "--csv" in argv:
        i = argv.index("--csv")
        csv_out = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    if len(argv) != 4:
        print(__doc__)
        return 2
    rows = list(csv.DictReader(open(argv[1], encoding="utf-8")))
    cfg = json.load(open(argv[2], encoding="utf-8"))
    rules = yaml.safe_load(open(argv[3], encoding="utf-8"))
    sizes, lic = cfg["sizes"], cfg["windows_licence_per_vcpu_month"]

    total = sum(float(r["monthly_cost"]) for r in rows)
    saving = defaultdict(float)
    count = defaultdict(int)
    recs = []
    extra_3yr = 0.0

    for r in rows:
        cost0 = float(r["monthly_cost"])
        if r["type"] == "vm":
            size, os_name, hb = r["size"], r["os"], r["hybrid_benefit"]
            cpu, mem, up = float(r["cpu_p95"]), float(r["mem_p95"]), float(r["uptime_pct"])
            base = sum(parts(sizes, lic, size, os_name, hb, up))
            k = cost0 / base if base else 1.0  # keeps the CSV cost as the baseline
            cost, steps = cost0, []

            rs = rules["rightsizing"]
            if cpu < rs["cpu_p95_below"] and mem < rs["memory_p95_below"]:
                new = pick_smaller(sizes, size, cpu, mem, rs)
                if new:
                    after = k * sum(parts(sizes, lic, new, os_name, hb, up))
                    saving["right-size"] += cost - after
                    count["right-size"] += 1
                    steps.append(f"resize to {new}")
                    cost, size = after, new

            if (rules["licensing"]["hybrid_benefit_for_windows"] and os_name == "windows"
                    and hb != "yes" and r["licence_owned"] == "yes"):
                after = k * sum(parts(sizes, lic, size, os_name, "yes", up))
                if cost - after > 0:
                    saving["hybrid benefit"] += cost - after
                    count["hybrid benefit"] += 1
                    steps.append("apply Hybrid Benefit")
                    cost, hb = after, "yes"

            sc = rules["schedule"]
            if r["environment"] in sc["applies_to_environments"] and up > sc["only_if_uptime_above_pct"]:
                after = k * sum(parts(sizes, lic, size, os_name, hb, sc["target_uptime_pct"]))
                saving["non-prod schedule"] += cost - after
                count["non-prod schedule"] += 1
                steps.append(f"schedule to {sc['target_uptime_pct']}% uptime")
                cost, up = after, sc["target_uptime_pct"]

            cm = rules["commitments"]
            if (r["environment"] in cm["environments"] and up >= cm["min_uptime_pct"]
                    and r["pricing"] == "payg"):
                compute = k * parts(sizes, lic, size, os_name, hb, up)[0]
                d1, d3 = cm["discount_1yr"], cm["discount_3yr"]
                d = d1 if cm["default_term"] == "1yr" else d3
                saving["reservation"] += compute * d
                count["reservation"] += 1
                extra_3yr += compute * (d3 - d)
                steps.append(f"reserve {size} ({cm['default_term']})")
                cost -= compute * d

            if steps:
                recs.append((r["resource"], r["customer"], "; ".join(steps), cost0, cost))

        else:
            o = rules["orphans"]
            action = None
            if r["type"] == "disk" and r["attached"] == "no" and int(r["age_days"]) >= o["unattached_disk_min_age_days"]:
                action = "snapshot then delete unattached disk"
                key = "delete orphans"
            elif r["type"] == "publicip" and r["attached"] == "no":
                action = "delete idle public IP"
                key = "delete orphans"
            elif r["type"] == "snapshot" and int(r["age_days"]) > o["snapshot_max_age_days"]:
                action = "delete after retention check"
                key = "delete orphans"
            elif r["type"] == "appplan" and r["attached"] == "no":
                action = "delete empty App Service plan"
                key = "delete orphans"
            if action:
                saving[key] += cost0
                count[key] += 1
                recs.append((r["resource"], r["customer"], action, cost0, 0.0))

    print(f"inventory: {len(rows)} resources, current monthly cost {total:,.2f}")
    print()
    print(f"{'action':<22}{'items':>6}{'monthly saving':>16}{'share':>8}")
    grand = 0.0
    for key in ["right-size", "hybrid benefit", "non-prod schedule", "reservation", "delete orphans"]:
        if count[key]:
            print(f"{key:<22}{count[key]:>6}{saving[key]:>16,.2f}{100 * saving[key] / total:>7.1f}%")
            grand += saving[key]
    print(f"{'total':<22}{'':>6}{grand:>16,.2f}{100 * grand / total:>7.1f}%")
    print(f"a 3 year term on the same reservations would add {extra_3yr:,.2f} a month")
    print()
    print("largest changes:")
    for name, cust, what, before, after in sorted(recs, key=lambda x: -(x[3] - x[4]))[:10]:
        print(f"  {name:<18} {cust:<20} {before:>8,.2f} -> {after:>8,.2f}  {what}")

    if csv_out:
        with open(csv_out, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["resource", "customer", "recommendation", "monthly_before", "monthly_after"])
            for rec in sorted(recs, key=lambda x: -(x[3] - x[4])):
                w.writerow([rec[0], rec[1], rec[2], f"{rec[3]:.2f}", f"{rec[4]:.2f}"])
        print(f"\nwrote {csv_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
