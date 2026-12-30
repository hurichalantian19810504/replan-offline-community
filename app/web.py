"""Small, loopback-only planner. Serve only explicit resources, never a directory."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import sys
from pathlib import Path

from app.budget import plan
from app.inputs import LIMIT, parse

ROOT = Path(__file__).resolve().parent.parent
ASSETS = {
    "/": ("ui/index.html", "text/html"),
    "/style.css": ("ui/style.css", "text/css"),
    "/planner.js": ("ui/planner.js", "text/javascript"),
    "/meeting.json": ("meeting.json", "application/json"),
}


class Handler(BaseHTTPRequestHandler):
    timeout = 5

    def log_message(self, *args):
        pass

    def _reply(self, status, data, mime="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; object-src 'none'; base-uri 'none'; "
                         "frame-ancestors 'none'; form-action 'none'; style-src 'self' 'unsafe-inline'")
        self.end_headers()
        self.wfile.write(data)

    @property
    def host(self):
        return "%s:%d" % self.server.server_address

    def do_GET(self):
        if self.headers.get("Host") != self.host:
            return self._reply(403, {})
        asset = ASSETS.get(self.path)
        if asset is None:
            return self._reply(404, {})
        self._reply(200, (ROOT / asset[0]).read_bytes(), asset[1])

    def do_POST(self):
        if self.headers.get("Transfer-Encoding") is not None:
            return self._reply(403, {})
        try:
            size = int(self.headers.get("Content-Length", "-1"))
        except ValueError:
            return self._reply(400, {"error": "Invalid Content-Length"})
        # A close with unread bytes can reset a loopback connection on Windows.
        # Drain at most a bounded request, even when returning a client error.
        payload = self.rfile.read(min(max(0, size), LIMIT + 1))
        if self.path != "/plan":
            return self._reply(404, {})
        if (self.headers.get("Host") != self.host
                or self.headers.get("Origin") != "http://" + self.host
                or self.headers.get_content_type() != "application/json"):
            return self._reply(403, {})
        if not 0 < size <= LIMIT:
            return self._reply(413, {"error": "Expected 1 byte to 128 KiB"})
        try:
            data = parse(payload)
        except ValueError as exc:
            return self._reply(400, {"error": str(exc)})
        self._reply(200, {"input": data, "result": plan(data)})


def make_server():
    return ThreadingHTTPServer(("127.0.0.1", 0), Handler)


def run(open_browser):
    """Start a fresh session. Closing the tab does not stop the server."""
    with make_server() as server:
        url = "http://%s:%s/" % server.server_address
        print(url, flush=True)
        print("Press Ctrl+C to stop Replan Offline.", file=sys.stderr)
        if open_browser:
            import webbrowser
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
