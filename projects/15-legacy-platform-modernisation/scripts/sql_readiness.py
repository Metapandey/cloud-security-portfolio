#!/usr/bin/env python3
"""Readiness check for a SQL Server 2014 to 2022 move.

Usage: sql_readiness.py DATABASES.csv TARGET.json
Exit code 1 when any blocker is found.
"""
import sys

from modlib import load_csv, load_json, report, split, yes


def check(rows, target):
    findings = []
    for row in rows:
        name = f"{row['instance']}/{row['database']}"
        size, compat = float(row["size_gb"]), int(row["compat_level"])
        if yes(row["uses_stretch"]):
            findings.append(("BLOCKER", name, "Stretch Database: " + target["removed_features"]["Stretch Database"]))
        days = int(row["days_since_checkdb"])
        if days > target["max_days_since_checkdb"]:
            findings.append(("BLOCKER", name, f"last DBCC CHECKDB {days} days ago, run it and fix corruption first"))
        if yes(row["uses_clr"]):
            findings.append(("WARN", name, "uses CLR assemblies, test them with CLR strict security on the new instance"))
        if int(row["linked_servers"]):
            findings.append(("WARN", name, f"{row['linked_servers']} linked server(s), recreate and test the providers"))
        if int(row["agent_jobs"]):
            findings.append(("INFO", name, f"{row['agent_jobs']} SQL Agent job(s) to script and move, including SFTP and file steps"))
        for feature in split(row["deprecated_features"]):
            findings.append(("WARN", name, f"uses deprecated feature: {feature}"))
        if yes(row["tde"]):
            findings.append(("INFO", name, "TDE on: back up the certificate and key and restore them on the target first"))
        if size >= target["large_database_gb"]:
            if row["recovery_model"].upper() == "FULL":
                findings.append(("INFO", name, f"{size:.0f} GB: use full backup, then differential and log restores to keep the cutover short"))
            else:
                findings.append(("WARN", name, f"{size:.0f} GB in {row['recovery_model']} recovery: switch to FULL before the sync, or plan a long outage"))
        if compat < target["target_compat_level"]:
            findings.append(("INFO", name, f"compat level {compat}: restore as is, capture a Query Store baseline, then raise to {target['target_compat_level']} per database"))
    return findings


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    rows, target = load_csv(argv[1]), load_json(argv[2])
    return report(check(rows, target), f"SQL readiness for {target['target_version']} ({len(rows)} databases)")


if __name__ == "__main__":
    sys.exit(main(sys.argv))
