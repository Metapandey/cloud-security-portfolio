import html
import json
import sqlite3
from contextlib import closing

from portfolio import result, unique


def execute(x):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute(
            "CREATE TABLE ticket(id TEXT PRIMARY KEY,team TEXT,status TEXT CHECK(status in ('open','closed')))"
        )
        try:
            with db:
                db.executemany(
                    "INSERT INTO ticket VALUES(:id,:team,:status)",
                    unique(x["tickets"]).values(),
                )
        except sqlite3.IntegrityError as exc:
            raise ValueError("Ticket import") from exc
        rows = [
            {"team": t, "total": n, "pending": p}
            for t, n, p in db.execute(
                "SELECT team,count(*),sum(status='open') FROM ticket GROUP BY team ORDER BY team"
            )
        ]
    body = "".join(
        f"<tr><th>{html.escape(r['team'])}</th><td>{r['pending']}</td><td>{r['total']}</td></tr>"
        for r in rows
    )
    page = (
        """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><title>Service desk</title><style>body{max-width:740px;margin:8vh auto;padding:1em;background:#061630;color:white;font:18px system-ui}table{width:100%;text-align:left}td,th{padding:1em;border-bottom:1px solid #357}th{color:#80ecff}</style><h1>Service desk</h1><table><tr><th>Team</th><th>Open</th><th>Total</th></tr>"""
        + body
        + "</table></html>"
    )
    return result(
        rows,
        [r["team"] for r in rows if r["pending"] > x["limit"]],
        **{"index.html": page, "tickets.json": json.dumps(rows)},
    )
