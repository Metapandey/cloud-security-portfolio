import http.client
import io
import json
import mailbox
import subprocess
import sys
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path

from test_projects import sample

import portfolio as p
from desk_server import make_server
from ledger import allocate


class Integrations(unittest.TestCase):
    def test_mcp(self):
        def rpc(i, method, **params):
            return dict(
                jsonrpc="2.0", method=method, params=params, **({"id": i} if i else {})
            )

        lines = [
            rpc(
                1,
                "initialize",
                protocolVersion="2025-06-18",
                capabilities={},
                clientInfo={"name": "test", "version": "1"},
            ),
            rpc(None, "notifications/initialized"),
            rpc(2, "tools/list"),
            rpc(3, "tools/call", name="search", arguments={"query": "leave"}),
            rpc(4, "tools/call", name="search", arguments={"query": "payroll"}),
            rpc(
                5,
                "tools/call",
                name="search",
                arguments={"query": "payroll", "groups": ["finance"]},
            ),
        ]
        proc = subprocess.run(
            [sys.executable, "search_server.py", str(p.load("52")[0] / "sample.json")],
            input="".join(json.dumps(x) + "\n" for x in lines),
            cwd=p.ROOT,
            capture_output=True,
            text=True,
            timeout=15,
            check=True,
        )
        reply = [json.loads(s) for s in proc.stdout.splitlines()]
        self.assertEqual(len(reply), 5)
        self.assertEqual(reply[1]["result"]["tools"][0]["name"], "search")
        self.assertIn("manager approval", reply[2]["result"]["content"][0]["text"])
        self.assertEqual(reply[3]["result"]["content"][0]["text"], "[]")
        self.assertIn("error", reply[4])
        self.assertNotIn("Payroll", proc.stdout)

    def test_service(self):
        with make_server(p.load("53")[0] / "sample.json", 0) as service:
            thread = threading.Thread(target=service.serve_forever, daemon=True)
            thread.start()
            try:
                for path, headers, status in [
                    ("/", {}, 200),
                    ("/api/teams", {}, 200),
                    ("/other", {}, 404),
                    ("/", {"Host": "other.invalid"}, 404),
                ]:
                    conn = http.client.HTTPConnection(
                        *service.server_address, timeout=4
                    )
                    conn.request("GET", path, headers=headers)
                    response = conn.getresponse()
                    data = response.read()
                    self.assertEqual(response.status, status)
                    if path == "/api/teams":
                        self.assertEqual(json.loads(data)[0]["pending"], 1)
                    conn.close()
            finally:
                service.shutdown()
                thread.join()

    def test_mail_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            file = Path(temp) / "mail.mbox"
            file.write_bytes(p.run("31", sample("31"))[1]["mail.mbox"])
            box = mailbox.mbox(file, create=False)
            try:
                message = next(iter(box))
                self.assertEqual(message["From"], "alice@new.example")
                self.assertEqual(
                    message.get_payload(decode=True).strip(), b"From the archive"
                )
            finally:
                box.close()
            self.assertFalse(p.run("31", sample("31", "exception"))[1])

    def test_restore(self):
        archive = p.run("I02", sample("I02"))[1]["recovery.zip"]
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            self.assertEqual(z.namelist(), ["restored-ledger.json"])
            self.assertEqual(json.loads(z.read(z.namelist()[0]))["total"], 100)
        bad = sample("I02")
        bad["points"][0]["files"][0]["path"] = "../bad.txt"
        with self.assertRaises(ValueError):
            p.run("I02", bad)

    def test_protected_outputs(self):
        for code in ["B01", "B02", "49", "58", "L03", "I02"]:
            self.assertFalse(p.run(code, sample(code, "exception"))[1])
        for change in [{"reviewed": ["unrelated"]}, {"limit": 0}]:
            self.assertFalse(p.run("L03", sample("L03") | change)[1])
        self.assertNotIn("Restricted", str(p.run("L03", sample("L03", "exception"))))
        self.assertNotIn("customer", p.run("B02", sample("B02"))[1]["minimized.json"])

    def test_html(self):
        for malicious in ["<script>hello</script>", "<img src=x>"]:
            self.assertNotIn(malicious, p.table({"v": malicious}))
            self.assertNotIn(
                malicious,
                p.run("58", sample("58") | {"name": malicious})[1]["index.html"],
            )

    def test_import(self):
        folder, _ = p.load("F02")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rows.csv"
            path.write_text(
                "id,team,model,input,output,completed\nabc,law,s,10000,2500,true\n",
                encoding="utf8",
            )
            data = p.import_rows(folder, sample("F02"), ["usage=" + str(path)])
            self.assertEqual(
                p.run("F02", data)[0]["result"]["teams"]["law"]["forecast_cents"], 6
            )
            path.write_text("a,a\n1,2", encoding="utf8")
            with self.assertRaises(ValueError):
                p.import_rows(folder, data, ["usage=" + str(path)])

    def test_ledger(self):
        for total in range(300):
            self.assertEqual(
                sum(allocate(total, {"a": 1, "b": 5, "c": 17}).values()), total
            )
        x = sample("F04")
        self.assertEqual(
            sum(r["total"] for r in p.run("F04", x)[0]["result"].values()), 233
        )
        twice = sample("55")
        twice["orders"].append(twice["orders"][0].copy())
        self.assertEqual(p.run("55", twice)[0]["result"]["retries"], 1)

    def test_duplicate_keys_and_invalid_shapes(self):
        with self.assertRaises(ValueError):
            json.loads('{"a":1,"a":2}', object_pairs_hook=p.obj)
        for change in [{"days": 0}, {"days": True}, {"usage": []}, {"days": -1}]:
            with self.assertRaises(ValueError):
                p.run("F02", sample("F02") | change)
