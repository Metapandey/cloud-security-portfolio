"""Fixture, packaging and publication guardrails for the offline atlas."""

import csv
import json
import re
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

import architecture
import portfolio
from walkthrough import LOCAL, REFERENCE, ROOT, examples


class AtlasTests(unittest.TestCase):
    def test_all_maps_match_and_are_standalone(self):
        self.assertEqual(
            (31, 52, 83), (len(REFERENCE), len(LOCAL), len(architecture.MAPS))
        )
        self.assertEqual(set(architecture.MAPS), set(REFERENCE) | set(LOCAL))
        for code, item in architecture.DIRECTORY.items():
            with self.subTest(code=code):
                directory = ROOT / item["path"]
                svg = (directory / "architecture.svg").read_text(encoding="utf8")
                self.assertEqual(svg, architecture.render(code))
                self.assertIn(
                    "](architecture.svg)",
                    (directory / "README.md").read_text(encoding="utf8"),
                )
                for element in ElementTree.fromstring(svg).iter():
                    self.assertIn(
                        element.tag.split("}")[-1],
                        {
                            "svg",
                            "desc",
                            "title",
                            "defs",
                            "radialGradient",
                            "linearGradient",
                            "stop",
                            "pattern",
                            "path",
                            "rect",
                            "g",
                            "text",
                            "ellipse",
                            "circle",
                        },
                    )
                    self.assertFalse(
                        any(
                            "href" in key or key.startswith("on")
                            for key in element.attrib
                        )
                    )

    def test_local_pairs_need_no_ambient_services(self):
        with (
            patch.dict("os.environ", {}, clear=True),
            patch("socket.socket", side_effect=AssertionError("network")),
        ):
            for code in LOCAL:
                with self.subTest(code=code):
                    pair = examples(code)
                    self.assertEqual(pair["sample"]["findings"], [])
                    self.assertTrue(pair["exception"]["findings"])

    def test_bad_numbers_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "fixture.json"
            for number in ["NaN", "Infinity", "-Infinity"]:
                p.write_text(number, encoding="utf8")
                with self.assertRaises(ValueError):
                    portfolio.read(p)

    def test_reserved_artifacts(self):
        with tempfile.TemporaryDirectory() as root:
            for name in ["result.json", "report.html"]:
                dest = Path(root) / "test"
                with self.assertRaises(ValueError):
                    portfolio.export(dest, {"project": "31"}, {name: "replacement"})
                self.assertFalse(dest.exists())

    def test_customer_inputs(self):
        folder = ROOT / REFERENCE["10"]["path"]
        generator = runpy.run_path(str(folder / "scripts/new_customer.py"))
        with (folder / "data/customers.csv").open(encoding="utf8") as source:
            rows = list(csv.DictReader(source))
        self.assertFalse(generator["validate"](rows))
        for row in rows:
            file = (
                folder
                / "terraform/customers"
                / (row["customer_code"] + "-" + row["environment"] + ".tfvars")
            )
            self.assertEqual(
                file.read_text(encoding="utf8"),
                generator["tfvars"](row, generator["carve"](row["address_space"])),
            )
        for k, v in [
            ("subscription_id", "incomplete"),
            ("owner", "two\nlines"),
            ("address_space", "::/16"),
        ]:
            self.assertTrue(generator["validate"]([{**rows[0], k: v}]))

    def test_pinned_workflows_and_cloud_boundary(self):
        for file in (ROOT / ".github/workflows").glob("*.yml"):
            workflow = file.read_text(encoding="utf8")
            for action in re.findall(r"uses: (\S+)", workflow):
                self.assertRegex(action, r"@\w{40}$")
            if "id-token: write" in workflow:
                self.assertIn(
                    "github.event.repository.private && github.ref == 'refs/heads/main' && vars.ENABLE_CLOUD_JOBS == 'true'",
                    workflow,
                )
        for k in ("06", "07"):
            for file in (ROOT / REFERENCE[k]["path"]).rglob("*.tf"):
                if ".terraform" not in file.parts:
                    self.assertNotRegex(
                        file.read_text(encoding="utf8"),
                        r'output "\w*(?:_key|_password|_secret_arn)"',
                    )

    def test_sample_database_is_ephemeral(self):
        # The two runs can reuse identifiers because each request owns its database.
        data = portfolio.read(ROOT / LOCAL["53"]["path"] / "sample.json")
        first, files = portfolio.run("53", data)
        self.assertEqual(first, portfolio.run("53", data)[0])
        self.assertIn("Content-Security-Policy", files["index.html"])
        self.assertEqual(json.loads(files["tickets.json"]), first["result"])
