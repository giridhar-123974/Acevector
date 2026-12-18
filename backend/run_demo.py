"""Zero-dependency demo API wrapping the classifier. No installs needed.
Run: python3 backend/run_demo.py   then POST /classify {"message": "..."}
"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from http.server import BaseHTTPRequestHandler, HTTPServer
from app.classifier import classify

class Handler(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        self._send(200, {"status": "ok", "service": "peopleflow-demo-api"}) if self.path == "/health" else self._send(404, {"error": "not found"})
    def do_POST(self):
        if self.path != "/classify":
            return self._send(404, {"error": "not found"})
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            message = str(data.get("message", "")).strip()
            if not message:
                return self._send(422, {"error": "message is required"})
            self._send(200, classify(message))
        except Exception as exc:
            self._send(400, {"error": str(exc)})
    def log_message(self, *args):
        pass

if __name__ == "__main__":
    print("PeopleFlow demo API on http://localhost:8765  (POST /classify)")
    HTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
