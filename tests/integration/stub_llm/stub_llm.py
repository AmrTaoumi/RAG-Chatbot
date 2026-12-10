"""Stand-in for OpenRouter's chat completions API, used by docker-compose.test.yml.

Every request gets the same answer, which cites source [1], so chat's citation check passes.
CI needs no API key, no internet and no daily free-tier quota. Standard library only, so it
runs in the plain python image with nothing to install.
"""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

COMPLETIONS_PATH = "/api/v1/chat/completions"
ANSWER = "This is the stub language model's answer, taken from source [1]."


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            self.send_json(200, {"status": "ok"})
        else:
            self.send_json(404, {"error": {"message": "not found"}})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            self.send_json(400, {"error": {"message": "body is not JSON"}})
            return
        if self.path != COMPLETIONS_PATH:
            self.send_json(404, {"error": {"message": "not found"}})
            return
        # like OpenRouter, a request without a key is refused, so a missing key shows up in the tests
        if not self.headers.get("Authorization", "").startswith("Bearer "):
            self.send_json(401, {"error": {"message": "no API key"}})
            return
        self.send_json(
            200,
            {
                "id": "stub-completion",
                "model": body.get("model", "stub"),
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": ANSWER},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 0, "completion_tokens": 0},
            },
        )

    def send_json(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
