"""Run fixed, offline examples. No live cloud or deployment commands."""

import argparse
import ast
import json
import re
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from datetime import date
from decimal import Decimal
from ipaddress import ip_network
from pathlib import Path

from portfolio import ROOT, ensure, read, run

REFERENCE = read(ROOT / "reference-projects.json")
LOCAL = read(ROOT / "local-projects.json")


def workload(folder):
    import yaml

    docs = yaml.safe_load_all(
        (folder / "k8s/sample-app.yaml").read_text(encoding="utf8")
    )
    specs = {doc["kind"]: doc["spec"] for doc in docs}
    deployment = specs["Deployment"]
    scaling = specs["HorizontalPodAutoscaler"]
    floor, peak = scaling["minReplicas"], scaling["maxReplicas"]
    budget = specs["PodDisruptionBudget"]["minAvailable"]
    ensure(0 < budget < floor <= deployment["replicas"] <= peak, "rollout limits")
    containers = deployment["template"]["spec"]["containers"]
    cpu = sum(
        int(c["resources"]["requests"]["cpu"].removesuffix("m")) for c in containers
    )
    ensure(
        cpu > 0
        and all(c["resources"]["requests"]["cpu"].endswith("m") for c in containers),
        "expected millicores",
    )
    return {
        "peak_millicores": cpu * peak,
        "voluntary_disruptions_at_floor": floor - budget,
    }


def sales(folder):
    # Reuse only the literal synthetic rows. Never execute the Databricks notebook.
    tree = ast.parse(
        (folder / "databricks/medallion_pipeline.py").read_text(encoding="utf8")
    )
    rows = next(
        ast.literal_eval(n.value)
        for n in tree.body
        if isinstance(n, ast.Assign)
        and isinstance(n.targets[0], ast.Name)
        and n.targets[0].id == "raw_rows"
    )
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute(
            "CREATE TABLE orders (id TEXT PRIMARY KEY, region TEXT, cents INTEGER)"
        )
        duplicates = rejects = 0
        for ident, day, region, _, quantity, price in rows:
            try:
                date.fromisoformat(day)
                count = int(quantity)
                cents = int(Decimal(price) * 100)
                if count <= 0 or cents < 0:
                    raise ValueError("invalid sale")
            except ValueError:
                rejects += 1
                continue
            try:
                db.execute(
                    "INSERT INTO orders VALUES(?,?,?)", (ident, region, count * cents)
                )
            except sqlite3.IntegrityError:
                duplicates += 1
        return {
            "duplicates": duplicates,
            "quarantine": rejects,
            "regional_cents": dict(
                db.execute("SELECT region,sum(cents) FROM orders GROUP BY region")
            ),
        }


def landing(folder):
    params = read(folder / "bicep/main.parameters.example.json")["parameters"]
    tags = params["tags"]["value"]
    missing = [k for k in ("owner", "cost_centre", "environment") if not tags.get(k)]
    days = params["logRetentionDays"]["value"]
    return {
        "missing_tags": missing,
        "days_short_of_90": max(0, 90 - days),
        "plans": len(set(params["defenderPlans"]["value"])),
    }


def recovery(folder):
    # Read the literal defaults from this example, not arbitrary HCL expressions.
    hcl = (folder / "terraform/variables.tf").read_text(encoding="utf8")

    def default(name):
        body = hcl.split('variable "' + name + '" {', 1)[1].split("}", 1)[0]
        return json.loads(re.search(r"(?m)^\s*default\s*=\s*(.+)$", body)[1])

    sample = (folder / "terraform/terraform.tfvars.example").read_text(encoding="utf8")
    primary = ip_network(re.search(r'primary_site_cidr\s*=\s*"([^"]+)"', sample)[1])
    vpc = ip_network(default("vpc_cidr"))
    parts = [
        ip_network(x)
        for x in default("private_subnet_cidrs") + default("ingress_subnet_cidrs")
    ]
    ensure(all(n.subnet_of(vpc) for n in parts), "Subnet outside recovery network")
    return {
        "primary_overlap": primary.overlaps(vpc),
        "subnets": len(parts),
        "collisions": sum(
            n.overlaps(m) for i, n in enumerate(parts) for m in parts[i + 1 :]
        ),
    }


MODELS = {
    "02": (workload, {"peak_millicores": 1000, "voluntary_disruptions_at_floor": 1}),
    "03": (
        sales,
        {
            "duplicates": 1,
            "quarantine": 3,
            "regional_cents": {"APAC": 3998, "EMEA": 10947},
        },
    ),
    "04": (landing, {"missing_tags": [], "days_short_of_90": 0, "plans": 4}),
    "06": (recovery, {"primary_overlap": False, "subnets": 4, "collisions": 0}),
}


def reference(code):
    spec = REFERENCE[code]
    folder = ROOT / spec["path"]
    if code in MODELS:
        calculate, expected = MODELS[code]
        result = calculate(folder)
        ensure(result == expected, f"{code} changed result: {result}")
        return json.dumps(result, indent=2)
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / "waves.csv"
        args = [str(output) if a == "{output}" else a for a in spec["args"]]
        proc = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                "-X",
                "utf8",
                "-c",
                "import runpy,sys;sys.argv=sys.argv[1:];sys.path.insert(0,'scripts');runpy.run_path(sys.argv[0],run_name='__main__')",
                *args,
            ],
            check=False,
            cwd=folder,
            capture_output=True,
            encoding="utf8",
            timeout=25,
            stdin=subprocess.DEVNULL,
        )
        ensure(
            proc.returncode == spec["expected_exit"]
            and spec["contains"] in proc.stdout
            and not proc.stderr,
            f"{code} unexpected outcome (exit {proc.returncode}): {proc.stderr[:450]}",
        )
        if code == "05":
            ensure(output.stat().st_size > 50, "missing wave plan")
        return proc.stdout.strip()


def examples(code):
    if code in REFERENCE:
        return {"Reference exercise": reference(code)}
    pairs = {}
    for name, status in (("sample", "ready"), ("exception", "review")):
        record, _ = run(code, read(ROOT / LOCAL[code]["path"] / (name + ".json")))
        ensure(record["status"] == status, code + " unexpected outcome")
        pairs[name] = record
    return pairs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    codes = sorted([*REFERENCE, *LOCAL])
    parser.add_argument("project", type=str.upper, choices=["ALL", *codes])
    choice = parser.parse_args().project
    if choice == "ALL":
        for code in codes:
            print(code, "matched", len(examples(code)), "example(s)")
    else:
        for label, value in examples(choice).items():
            print(label)
            print(value if isinstance(value, str) else json.dumps(value, indent=2))
