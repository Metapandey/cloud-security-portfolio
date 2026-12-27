#!/usr/bin/env python3
"""Run the sample checks of every project that has them and fail when one breaks.

Usage, from the repository root:
    run_sample_checks.py [PROJECT_NUMBER ...]     default: every project with scripts/run-sample-checks.sh

The sample data has deliberate weaknesses, so run-sample-checks.sh exits 0 even when controls fail. This
script looks for what must never appear in the output (a crash, a missing file, a failed self-check) and
runs each project's own validator, whose exit code does count. Standard library only.
"""
import glob
import os
import re
import subprocess
import sys

BROKEN = re.compile(r"^Traceback |^\w*Error: |command not found|No such file or directory|Permission denied|"
                    r"\b[1-9]\d* failed\b|\bCHK-\d+\b.*\bFAIL\b", re.M)
VALIDATORS = {
    "24": ["scripts/check_detections.py", "config/detection-standard.json"],
    "25": ["scripts/check_assessment.py", "config/assessment-standard.json", "--export", "data/tenant-export.sample.json",
           "--expected", "data/expected-findings.json"],
    "26": ["scripts/validate_baseline.py", "config/baseline-standard.json"],
    "27": ["scripts/validate_labels.py", "config/label-standard.json"],
    "28": ["scripts/validate_dlp.py", "config/dlp-standard.json"],
}


def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout


def main(only):
    failed = 0
    scripts = sorted(glob.glob("projects/*/scripts/run-sample-checks.sh"))
    if not scripts:
        sys.exit("no sample checks found, run this from the repository root")
    for path in scripts:
        folder = os.path.dirname(os.path.dirname(path))
        number = os.path.basename(folder)[:2]
        if only and number not in only:
            continue
        code, out = run(["bash", "scripts/run-sample-checks.sh"], folder)
        problems = [f"exit code {code}"] if code else []
        problems += sorted({line.strip() for line in out.splitlines() if BROKEN.search(line)})
        if not out.strip():
            problems.append("no output")
        if number in VALIDATORS:
            code, text = run([sys.executable, *VALIDATORS[number]], folder)
            if code:
                problems.append(f"{VALIDATORS[number][0]} exit code {code}: {text.strip().splitlines()[-1] if text.strip() else 'no output'}")
        print(f"{'FAIL' if problems else 'ok  '}  {os.path.basename(folder)}")
        for p in problems:
            print(f"      {p}")
            print(f"::error title=sample checks {number}::{p}")
        failed += bool(problems)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
