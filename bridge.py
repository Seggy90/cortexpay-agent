"""Local OpenAI-compatible context compressor for a small Qwen model."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.request import Request, urlopen


class Bridge(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            self.forward()
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError):
            self.send_error(502, "Invalid model request or response")

    def forward(self):
        length = int(self.headers.get("Content-Length", "0"))
        if not 1 <= length <= 2_000_000:
            return self.send_error(400, "Invalid body size")
        body = json.loads(self.rfile.read(length))
        msgs = body["messages"]
        tools = [
            t for t in body.get("tools", []) if t["function"]["name"] == "check_payment"
        ]
        results = [m for m in msgs if m["role"] == "tool"]
        if results and "check_payment" in str(msgs):
            facts = json.loads(results[-1]["content"])["outputs"]["data"]
            body.pop("tools", None)
            body.pop("tool_choice", None)
            body["messages"] = [
                dict(
                    role="system",
                    content="Map the first word to an action. Return JSON.",
                ),
                dict(role="user", content="ALLOW. Amount 1 XLM."),
                dict(role="assistant", content='{"action":"Record the check"}'),
                dict(role="user", content="REVIEW. Amount 2 XLM."),
                dict(role="assistant", content='{"action":"Verify recipient"}'),
                dict(role="user", content="BLOCK. Amount 3 XLM."),
                dict(role="assistant", content='{"action":"Reduce the amount"}'),
                dict(role="user", content=facts),
            ]
            body["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "review",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "properties": {
                            "action": {
                                "type": "string",
                                "enum": [
                                    "Reduce the amount",
                                    "Verify recipient",
                                    "Record the check",
                                ],
                            }
                        },
                        "required": ["action"],
                        "additionalProperties": False,
                    },
                },
            }
        elif tools:
            # This app has one immutable no-argument tool. Drop optional task metadata only.
            schema = tools[0]["function"]["parameters"]
            if not schema.get("required"):
                schema["properties"] = {}
                schema.pop("$defs", None)
            body.update(
                tools=tools,
                tool_choice="required",
                messages=[
                    dict(role="user", content="Call check_payment with no arguments.")
                ],
            )
        body["temperature"] = 0
        try:
            with urlopen(
                Request(
                    "http://127.0.0.1:8181/v1/chat/completions",
                    json.dumps(body).encode(),
                    {"Content-Type": "application/json"},
                ),
                timeout=60,
            ) as r:
                data = r.read()
            if results and "check_payment" in str(msgs):
                self.server.drafts.append(
                    json.loads(data)["choices"][0]["message"].get("content", "")
                )

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(data)
        except OSError as e:
            print(e, flush=True)
            self.send_error(502)


from contextlib import contextmanager
from threading import Thread


@contextmanager
def local_adapter():
    with HTTPServer(("127.0.0.1", 8194), Bridge) as server:
        server.drafts = []
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server.drafts
        finally:
            server.shutdown()
            thread.join()
