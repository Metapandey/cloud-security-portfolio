"""Independent expected results plus both branches and invalid inputs for each tool."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import portfolio as p

# Result path, expected value, fragment of the negative case finding.
CHECKS = {
    "31": ("migrated", ["m2"], "m2"),
    "32": ("rings", [["pc1"]], "pc3"),
    "33": ("bypass_paths", {}, "db"),
    "34": ("recall", 1, "u1"),
    "35": ("scheduled/0/due", "2026-04-19", "workstation"),
    "36": ("changes", {}, "worker"),
    "37": ("coverage_pct", 100, "AC1"),
    "38": ("elapsed_minutes/restored", 40, "Invalid transition"),
    "39": ("waves", [["identity"], ["ledger"]], "ledger"),
    "40": ("10.0.1.8/alternate", "west", "10.0.2.9"),
    "41": ("0/oldest", 8, "fw1"),
    "42": ("r1/expires", 200, "r2"),
    "43": ("usable", 65, "two"),
    "44": ("approved", 1, "case1"),
    "45": ("departments/IT/activation_pct", 50, "a"),
    "47": ("0/rate_pct", 1.5, "v1"),
    "48": ("cases/0/citation_ok", True, "fact2"),
    "49": ("approved", 1, "unknown"),
    "50": ("answer", "Leave requests require manager approval.", "Unsupported"),
    "51": ("sources", ["leave"], "No authorized"),
    "52": ("hits/0/id", "leave", "No visible"),
    "53": ("0/pending", 1, "finance"),
    "54": ("changes", 0, "admin"),
    "55": ("total_cents", 11000, "q2"),
    "56": ("kept/vol1", "grace period", "vol1"),
    "57": ("job1", [], "job1"),
    "58": ("sections", 2, "HTTPS"),
    "59": ("0/page", 1, "No supporting"),
    "F01": ("teams/legal/total", 1851, "invoice"),
    "F02": ("teams/law/forecast_cents", 8, "law"),
    "F03": ("delta", 2400, "approval"),
    "F04": ("app/total", 62, "cpu"),
    "F05": ("proposals/0/cpu_p95", 14, "worker"),
    "F06": ("0/owner", "FinOps", "bill"),
    "B01": ("zones", 3, "overlap"),
    "B02": ("accepted_cents", 99, "1"),
    "B03": ("0/deadline", "2026-04-01", "storage"),
    "B04": ("cases", {}, "a"),
    "B05": ("loss_minutes", 4, "Ledger"),
    "L01": ("protected", ["m1", "s1"], "mail"),
    "L02": ("action_count", 0, "memo"),
    "L03": ("references", ["brief"], "No authorized"),
    "L04": ("eligible_for_review", ["rec1"], "rec1"),
    "D01": ("SOC 2/access", "current", "escalate"),
    "D02": ("0/days_left", 20, "req1"),
    "D03": ("ranking/0/score", 4, "ops"),
    "D04": ("total_files", 35, "55"),
    "I01": ("mean_recovery", 24, "inc"),
    "I02": ("selected", "snap1", "RPO"),
    "I03": ("0/blocked_pct", 3, "privacy"),
    "A01": ("remaining/team", 40, "r2"),
    "A02": ("approved/0/rollback", "r0", "r1"),
}


def sample(k, file="sample"):
    return p.read(p.load(k)[0] / (file + ".json"))


def exercise(k):
    def test(self):
        path, value, error = CHECKS[k]
        data = sample(k)
        with patch(
            "socket.socket", side_effect=AssertionError("Unexpected network call")
        ):
            success, artifacts = p.run(k, data)
            adverse, _ = p.run(k, sample(k, "exception"))
        self.assertEqual(success["status"], "ready")
        node = success["result"]
        for step in path.split("/"):
            node = node[int(step) if isinstance(node, list) else step]
        self.assertEqual(node, value)
        self.assertEqual(adverse["status"], "review")
        self.assertIn(error, json.dumps(adverse["findings"]))
        for bad in [
            {},
            data | {"unexpected": "value"},
            data | {next(iter(data)): None},
        ]:
            with self.assertRaises(ValueError):
                p.run(k, bad)
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "out"
            p.export(dest, success, artifacts)
            self.assertEqual(p.read(dest / "result.json")["status"], "ready")
            self.assertTrue((dest / "report.html").is_file())
            with self.assertRaises(ValueError):
                p.export(dest, adverse, {})

    return test


class Cases(unittest.TestCase):
    def test_manifest(self):
        self.assertEqual(set(CHECKS), set(p.read(p.ROOT / "local-projects.json")))
        self.assertEqual(len(CHECKS), 52)


for code in CHECKS:
    setattr(Cases, "test_" + code, exercise(code))
