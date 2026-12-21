import json
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

model_lock = Lock()

from agent import analyze, approve, database


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return obj


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def parse_request(self):
        if not super().parse_request():
            return False
        if self.headers.get_all("Host") != ["127.0.0.1:8794"]:
            self.send_error(403)
            return False
        return True

    def reply(self, obj, status=200, mime="application/json"):
        scripts = "'none'"
        if mime.startswith("text/html"):
            nonce = secrets.token_urlsafe(24)
            scripts = f"'nonce-{nonce}'"
            obj = obj.replace(b"<script>", f'<script nonce="{nonce}">'.encode(), 1)
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            f"default-src 'self'; script-src {scripts}; style-src 'self' 'unsafe-inline'; "
            "object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.end_headers()
        self.wfile.write(obj if isinstance(obj, bytes) else json.dumps(obj).encode())

    def do_GET(self):
        if self.path in ("/", "/logo.svg"):
            logo = self.path != "/"
            return self.reply(
                Path(__file__).with_name("logo.svg" if logo else "index.html").read_bytes(),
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
            self.headers.get_all("Origin") != ["http://127.0.0.1:8794"]
            or self.headers.get_all("Content-Type") != ["application/json"]
        ):
            return self.reply({}, 403)
        try:
            lengths = self.headers.get_all("Content-Length", [])
            if ("Transfer-Encoding" in self.headers or len(lengths) != 1
                    or not lengths[0].isascii() or not lengths[0].isdigit()):
                return self.reply({"error": "Invalid body framing"}, 400)
            length = int(lengths[0])
            if not 1 <= length <= 500:
                return self.reply({"error": "Invalid body size"}, 400)
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError("Incomplete body")
            data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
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
                if not model_lock.acquire(blocking=False):
                    return self.reply({"error": "Model busy; retry later"}, 503)
                try:
                    try:
                        report = analyze(**data)
                    except ValueError:
                        return self.reply({"error": "Check recipient, whole XLM amounts and model configuration."}, 400)
                    return self.reply(report)
                finally:
                    model_lock.release()
            self.reply({}, 404)
        except ValueError:
            self.reply({"error": "Invalid request or ineligible review"}, 400)
        except Exception:
            self.reply({"error": "Service unavailable. Check local model and SDK logs."}, 503)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8794), Handler).serve_forever()
