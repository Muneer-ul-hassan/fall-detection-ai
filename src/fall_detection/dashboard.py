from __future__ import annotations
import json, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

class StatusStore:
    def __init__(self):
        self._lock = threading.Lock()
        self.status = {"state": "NO_PERSON", "camera_id": "room-1", "angle_deg": None, "alerts": []}
    def update(self, **kw):
        with self._lock:
            self.status.update(kw)
    def add_alert(self, event: dict):
        with self._lock:
            self.status["alerts"] = (self.status["alerts"] + [event])[-50:]
    def snapshot(self):
        with self._lock:
            return json.loads(json.dumps(self.status))

def make_server(store: StatusStore, host="127.0.0.1", port=8080):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/api/status":
                body = json.dumps(store.snapshot()).encode(); ctype = "application/json"
            elif self.path == "/health":
                body = b'{"ok": true}'; ctype = "application/json"
            else:
                s = store.snapshot()
                body = (f"<!doctype html><title>Fall Detection</title>"
                        f"<h1>Fall Detection Dashboard</h1>"
                        f"<p>Camera: {s['camera_id']}</p><p>State: <b>{s['state']}</b></p>"
                        f"<p>Torso angle: {s['angle_deg']}</p>"
                        f"<p>Alerts: {len(s['alerts'])}</p>"
                        f"<p><a href='/api/status'>/api/status</a></p>").encode()
                ctype = "text/html; charset=utf-8"
            self.send_response(200); self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body))); self.end_headers()
            self.wfile.write(body)
        def log_message(self, *a):
            pass
    return ThreadingHTTPServer((host, port), Handler)

def serve(store=None, host="127.0.0.1", port=8080):
    server = make_server(store or StatusStore(), host, port)
    print(f"dashboard http://{host}:{port}")
    server.serve_forever()
