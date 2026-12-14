"""Stand-in for the MARP website, used by docker-compose.test.yml.

Ingestion's MARP_URL points here, so POST /discover runs the real discovery and fetcher code
without touching lancaster.ac.uk. Standard library only, like the stub LLM.

- /robots.txt allows everything, with a 1 second crawl delay so the tests stay quick.
- /marp/ lists one PDF. Its link has a new ID on every request, so every discovery run finds
  a document it hasn't seen before, and the tests can run again on the same stack.
- /pdfs/<name>.pdf serves the sample PDF from the extraction unit tests.
"""

import json
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SAMPLE_PDF = "/fixtures/sample.pdf"
TITLE = "Integration Test Regulations"
LAST_MODIFIED = "Mon, 07 Dec 2026 09:00:00 GMT"
ROBOTS = "User-agent: *\nAllow: /\nCrawl-delay: 1\n"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            self.send(200, "application/json", json.dumps({"status": "ok"}).encode())
        elif self.path == "/robots.txt":
            self.send(200, "text/plain", ROBOTS.encode())
        elif self.path == "/marp/":
            page = f'<html><body><a href="/pdfs/{uuid.uuid4()}.pdf">{TITLE}</a></body></html>'
            self.send(200, "text/html", page.encode())
        elif self.path.startswith("/pdfs/") and self.path.endswith(".pdf"):
            with open(SAMPLE_PDF, "rb") as f:
                self.send(200, "application/pdf", f.read(), {"Last-Modified": LAST_MODIFIED})
        else:
            self.send(404, "text/plain", b"not found")

    def send(self, status, content_type, body, headers=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
