#!/usr/bin/env python3
"""Regenerate the synthetic sample data in data/.

Everything here is invented. Customer names are Contoso examples, costs come from a
seeded random generator and the prices come from config/vm-sizes.json. Run it from the
project folder:  python3 scripts/generate_sample_data.py
"""
import csv
import json
import os
import random
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SIZES = json.load(open(os.path.join(ROOT, "config", "vm-sizes.json"), encoding="utf-8"))


def vm_cost(size, os_name, hybrid, uptime):
    s = SIZES["sizes"][size]
    compute = s["month"] * uptime / 100
    licence = 0 if (os_name == "linux" or hybrid == "yes") else SIZES["windows_licence_per_vcpu_month"] * s["vcpu"] * uptime / 100
    return round(compute + licence, 2)


# name, customer, env, size, os, cpu_p95, mem_p95, uptime, hybrid_benefit, licence_owned, pricing, tag overrides
VMS = [
    ("vm-bank-app01", "contoso-bank", "prod", "Standard_D8s_v5", "windows", 22, 41, 100, "no", "yes", "payg", {}),
    ("vm-bank-app02", "contoso-bank", "prod", "Standard_D8s_v5", "windows", 24, 44, 100, "no", "yes", "payg", {}),
    ("vm-bank-sql01", "contoso-bank", "prod", "Standard_E16s_v5", "windows", 58, 78, 100, "yes", "yes", "reserved", {}),
    ("vm-bank-web01", "contoso-bank", "prod", "Standard_D4s_v5", "linux", 48, 52, 100, "no", "no", "payg", {}),
    ("vm-bank-web02", "contoso-bank", "prod", "Standard_D4s_v5", "linux", 46, 50, 100, "no", "no", "payg", {}),
    ("vm-bank-jump01", "contoso-bank", "prod", "Standard_D4s_v5", "windows", 9, 22, 100, "no", "yes", "payg", {}),
    ("vm-bank-test01", "contoso-bank", "test", "Standard_D8s_v5", "windows", 14, 30, 100, "no", "yes", "payg", {}),
    ("vm-bank-test02", "contoso-bank", "test", "Standard_D4s_v5", "linux", 18, 35, 96, "no", "no", "payg", {}),
    ("vm-bank-dev01", "contoso-bank", "dev", "Standard_D4s_v5", "linux", 11, 28, 100, "no", "no", "payg", {}),
    ("vm-bank-dev02", "contoso-bank", "dev", "Standard_B4ms", "linux", 30, 40, 74, "no", "no", "payg", {"owner": ""}),
    ("vm-health-ehr01", "contoso-health", "prod", "Standard_E8s_v5", "windows", 40, 70, 100, "no", "yes", "payg", {}),
    ("vm-health-ehr02", "contoso-health", "prod", "Standard_E8s_v5", "windows", 38, 66, 100, "no", "yes", "payg", {}),
    ("vm-health-app01", "contoso-health", "prod", "Standard_D8s_v5", "windows", 19, 33, 100, "no", "yes", "payg", {}),
    ("vm-health-file01", "contoso-health", "prod", "Standard_D4s_v5", "windows", 12, 38, 100, "yes", "yes", "reserved", {}),
    ("vm-health-int01", "contoso-health", "prod", "Standard_D4s_v5", "linux", 33, 47, 99, "no", "no", "payg", {}),
    ("vm-health-test01", "contoso-health", "test", "Standard_E4s_v5", "windows", 16, 36, 100, "no", "no", "payg", {}),
    ("vm-health-dev01", "contoso-health", "dev", "Standard_D8s_v5", "linux", 8, 20, 100, "no", "no", "payg", {"cost_centre": "CC-12"}),
    ("vm-hosp-pos01", "contoso-hospitality", "prod", "Standard_D4s_v5", "windows", 31, 49, 100, "no", "yes", "payg", {}),
    ("vm-hosp-pos02", "contoso-hospitality", "prod", "Standard_D4s_v5", "windows", 29, 46, 100, "no", "yes", "payg", {}),
    ("vm-hosp-erp01", "contoso-hospitality", "prod", "Standard_E4s_v5", "windows", 44, 68, 100, "no", "no", "payg", {}),
    ("vm-hosp-web01", "contoso-hospitality", "prod", "Standard_B4ms", "linux", 52, 45, 100, "no", "no", "payg", {}),
    ("vm-hosp-batch01", "contoso-hospitality", "prod", "Standard_D8s_v5", "linux", 62, 55, 41, "no", "no", "payg", {}),
    ("vm-hosp-test01", "contoso-hospitality", "test", "Standard_D8s_v5", "windows", 7, 18, 100, "no", "yes", "payg", {}),
    ("vm-hosp-test02", "contoso-hospitality", "test", "Standard_D8s_v5", "linux", 10, 21, 100, "no", "no", "payg", {"environment": "production"}),
    ("vm-hosp-dev01", "contoso-hospitality", "dev", "Standard_D4s_v5", "linux", 13, 25, 88, "no", "no", "payg", {}),
    ("vm-hosp-dev02", "contoso-hospitality", "dev", "Standard_E4s_v5", "linux", 15, 32, 100, "no", "no", "payg", {"owner": "", "cost_centre": ""}),
]

APPS = {"contoso-bank": "core-banking", "contoso-health": "records", "contoso-hospitality": "bookings"}
CC = {"contoso-bank": "CC-1100", "contoso-health": "CC-2200", "contoso-hospitality": "CC-3300"}
OWNER = {"contoso-bank": "platform-bank@contoso.example", "contoso-health": "platform-health@contoso.example",
         "contoso-hospitality": "platform-hosp@contoso.example"}

# name, type, customer, env, attached, age_days, monthly_cost, tag overrides
OTHER = [
    ("disk-bank-old01", "disk", "contoso-bank", "test", "no", 96, 38.4, {}),
    ("disk-bank-old02", "disk", "contoso-bank", "dev", "no", 41, 19.2, {}),
    ("disk-health-old01", "disk", "contoso-health", "test", "no", 210, 76.8, {"owner": ""}),
    ("disk-hosp-old01", "disk", "contoso-hospitality", "test", "no", 33, 51.2, {}),
    ("disk-hosp-old02", "disk", "contoso-hospitality", "dev", "no", 9, 12.8, {}),
    ("disk-bank-data01", "disk", "contoso-bank", "prod", "yes", 400, 122.9, {}),
    ("pip-bank-old01", "publicip", "contoso-bank", "test", "no", 120, 3.65, {}),
    ("pip-health-old01", "publicip", "contoso-health", "dev", "no", 75, 3.65, {}),
    ("pip-hosp-old01", "publicip", "contoso-hospitality", "test", "no", 60, 3.65, {}),
    ("pip-hosp-web01", "publicip", "contoso-hospitality", "prod", "yes", 300, 3.65, {}),
    ("snap-bank-2025a", "snapshot", "contoso-bank", "prod", "no", 330, 24.0, {}),
    ("snap-health-2026a", "snapshot", "contoso-health", "prod", "no", 150, 18.5, {}),
    ("snap-hosp-2026b", "snapshot", "contoso-hospitality", "test", "no", 100, 9.0, {}),
    ("snap-hosp-2026c", "snapshot", "contoso-hospitality", "prod", "no", 20, 6.5, {}),
    ("stbankdata01", "storage", "contoso-bank", "prod", "yes", 500, 410.0, {}),
    ("sthealthdocs01", "storage", "contoso-health", "prod", "yes", 480, 365.0, {"application": ""}),
    ("sthospmedia01", "storage", "contoso-hospitality", "prod", "yes", 380, 148.0, {}),
    ("asp-hosp-old01", "appplan", "contoso-hospitality", "dev", "no", 200, 73.0, {}),
]

COLS = ["resource", "type", "customer", "environment", "size", "os", "cpu_p95", "mem_p95", "uptime_pct",
        "hybrid_benefit", "licence_owned", "pricing", "attached", "age_days", "monthly_cost",
        "tag_customer", "tag_environment", "tag_owner", "tag_cost_centre", "tag_application"]


def tags(customer, env, over):
    t = {"customer": customer, "environment": env, "owner": OWNER[customer],
         "cost_centre": CC[customer], "application": APPS[customer]}
    t.update(over)
    return t


def write_inventory():
    rows = []
    for (n, c, e, size, osn, cpu, mem, up, hb, lic, price, over) in VMS:
        t = tags(c, e, over)
        rows.append([n, "vm", c, e, size, osn, cpu, mem, up, hb, lic, price, "yes", 365,
                     vm_cost(size, osn, hb, up), t["customer"], t["environment"], t["owner"],
                     t["cost_centre"], t["application"]])
    for (n, typ, c, e, att, age, cost, over) in OTHER:
        t = tags(c, e, over)
        rows.append([n, typ, c, e, "", "", "", "", "", "", "", "", att, age, cost, t["customer"],
                     t["environment"], t["owner"], t["cost_centre"], t["application"]])
    with open(os.path.join(ROOT, "data", "resources.sample.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        w.writerows(rows)
    return len(rows)


# Daily base cost per customer, environment and meter category.
BASE = {
    "contoso-bank": {"prod": {"Virtual Machines": 330, "Storage": 85, "Azure SQL": 120, "Networking": 60, "Software licences": 70},
                      "nonprod": {"Virtual Machines": 70, "Storage": 14, "Azure SQL": 12, "Networking": 6, "Software licences": 10}},
    "contoso-health": {"prod": {"Virtual Machines": 240, "Storage": 70, "Azure SQL": 45, "Networking": 32, "Software licences": 52},
                        "nonprod": {"Virtual Machines": 42, "Storage": 10, "Azure SQL": 6, "Networking": 4, "Software licences": 6}},
    "contoso-hospitality": {"prod": {"Virtual Machines": 150, "Storage": 38, "Azure SQL": 28, "Networking": 24, "Software licences": 30},
                             "nonprod": {"Virtual Machines": 55, "Storage": 10, "Azure SQL": 6, "Networking": 5, "Software licences": 6}},
}
GROWTH = {"contoso-bank": 0.0006, "contoso-health": 0.0012, "contoso-hospitality": 0.0030}


def write_costs():
    rnd = random.Random(13)
    start, end = date(2026, 9, 1), date(2026, 11, 26)
    rows = []
    d = start
    while d <= end:
        day = (d - start).days
        for cust, envs in BASE.items():
            for env, cats in envs.items():
                for cat, base in cats.items():
                    v = base * (1 + GROWTH[cust] * day) * rnd.uniform(0.96, 1.04)
                    if env == "nonprod" and d.weekday() >= 5:
                        v *= 0.55
                    # Planted incident: a scale set left running in a hospitality test subscription.
                    if cust == "contoso-hospitality" and env == "nonprod" and cat == "Virtual Machines" and d >= date(2026, 11, 24):
                        v *= 3.4
                    # A small slice of cost that carries no cost centre tag.
                    cc = CC[cust]
                    rows.append([d.isoformat(), cust, env, cc, cat, round(v * 0.94, 2)])
                    rows.append([d.isoformat(), cust, env, "untagged", cat, round(v * 0.06, 2)])
        d += timedelta(days=1)
    with open(os.path.join(ROOT, "data", "cost-daily.sample.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "customer", "environment", "cost_centre", "meter_category", "cost"])
        w.writerows(rows)
    return len(rows)


if __name__ == "__main__":
    print(f"resources.sample.csv: {write_inventory()} rows")
    print(f"cost-daily.sample.csv: {write_costs()} rows")
