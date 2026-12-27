import unittest
import json
import re
from evaluate import ROOT
from evaluate import evaluate, LABS


class Labs(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(len(LABS), 24)
        for code, lab in LABS.items():
            with self.subTest(code=code):
                sample = lab["sample"]
                self.assertEqual(evaluate(code, sample)["decision"], "pass")
                self.assertEqual(evaluate(code, sample | lab["change"])["decision"], "review")
                with self.assertRaises(ValueError):
                    evaluate(code, {})
                for field in sample:
                    with self.assertRaises(ValueError):
                        evaluate(code, sample | {field: None})

    def test_infrastructure_inputs(self):
        for number, name in [("04", "bank"), ("13", "forecast")]:
            folder = next((ROOT.parent / "projects").glob(number + "-*"))
            module = (folder / "terraform/variables.tf").read_text(encoding="utf8")
            fields = json.loads((ROOT / (name + ".tfvars.json")).read_text(encoding="utf8"))
            self.assertFalse(set(fields) - set(re.findall('variable "([^"]+)"', module)))

    def test_edges(self):
        for code, fields in [
            ("L04", dict(approvals=["ops", "ops"])), ("L03", dict(citations=["unrelated"])),
            ("L03", dict(reviewed=False)), ("F02", dict(logged_body=True)),
            ("I01", dict(custody=["SOC"])), ("I03", dict(requests=99)),
            ("A02", dict(reviewer="ml")), ("D01", dict(exception_due_in=-1)),
            ("B05", dict(reconciled=False)), ("A01", dict(quota=0)),
            ("F03", dict(proposed=700, approver="dev"))
        ]:
            with self.subTest(code=code):
                self.assertEqual(evaluate(code, LABS[code]["sample"] | fields)["decision"], "review")

    def test_totals(self):
        self.assertEqual(evaluate("F02", LABS["F02"]["sample"])["measure"]["30_days"], 300)
        self.assertEqual(sum(evaluate("F04", LABS["F04"]["sample"])["measure"].values()), 400)
        self.assertEqual(evaluate("F03", LABS["F03"]["sample"] | dict(proposed=540))["decision"], "pass")
        with self.assertRaises(ValueError):
            evaluate("F02", LABS["F02"]["sample"] | dict(days=0))


if __name__ == "__main__":
    unittest.main()
