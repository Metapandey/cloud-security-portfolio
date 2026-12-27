"""Read-only loopback view for a single trusted local snapshot."""

import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from portfolio import load, read, run


def make_server(source, port=8765):
    _, files = run("53", read(source))
    routes = {
        "/": ("index.html", "text/html"),
        "/api/teams": ("tickets.json", "application/json"),
    }

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(5)
            super().setup()

        def log_message(self, *args):
            pass

        def do_GET(self):
            if (
                self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}"
                or self.path not in routes
            ):
                self.send_error(404)
                return
            filename, mime = routes[self.path]
            content = files[filename].encode()
            self.send_response(200)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'",
            )
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.end_headers()
            self.wfile.write(content)

    return HTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    with make_server(
        Path(sys.argv[1]) if len(sys.argv) > 1 else load("53")[0] / "sample.json"
    ) as server:
        print("Local viewer at http://127.0.0.1:8765/")
        server.serve_forever()
