import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from agent import analyze, approve, database


class Handler(BaseHTTPRequestHandler):
    def reply(self, obj, status=200, mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(obj if isinstance(obj, bytes) else json.dumps(obj).encode())

    def do_GET(self):
        if self.path in ("/", "/logo.svg"):
            logo = self.path != "/"
            return self.reply(
                Path("logo.svg" if logo else "index.html").read_bytes(),
                200,
                "image/svg+xml" if logo else "text/html; charset=utf-8",
            )
        if self.path == "/history":
            with database() as db:
                return self.reply(
                    [
                        dict(json.loads(r), approved=bool(a))
                        for r, a in db.execute(
                            "SELECT report,approved FROM checks ORDER BY rowid DESC LIMIT 20"
                        )
                    ]
                )
        self.reply({}, 404)

    def do_POST(self):
        if (
            self.headers.get("Origin") != "http://127.0.0.1:8794"
            or self.headers.get("Content-Type") != "application/json"
        ):
            return self.reply({}, 403)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 500:
                return self.reply({"error": "Invalid body size"}, 400)
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError("Expected JSON object")
            if self.path == "/approve":
                if set(data) != {"session"} or not isinstance(data["session"], str):
                    raise ValueError("Invalid session")
                approve(data["session"])
                return self.reply({})
            if self.path == "/run":
                if set(data) != {"recipient", "amount", "limit", "live"}:
                    raise ValueError("Invalid request fields")
                return self.reply(analyze(**data))
            self.reply({}, 404)
        except ValueError as e:
            self.reply({"error": str(e)[:150]}, 400)
        except Exception as e:
            self.reply(
                {
                    "error": type(e).__name__
                    + " • Check the local model on port 8181 and SDK logs."
                },
                503,
            )


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 8794), Handler).serve_forever()
