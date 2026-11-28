"""本地假接口服务，用于演示与 CI 冒烟，不依赖外网。"""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

TOKEN = "demo-token-123"


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path == "/login":
            self._send(200, {"authenticated": True, "token": TOKEN})
        else:
            self._send(404, {"error": "not found"})

    def do_GET(self):
        if self.path.startswith("/profile"):
            if TOKEN in self.path:
                self._send(200, {"user": "demo", "ok": True})
            else:
                self._send(401, {"error": "unauthorized"})
        elif self.path.startswith("/health"):
            self._send(200, {"status": "ok"})
        else:
            self._send(404, {"error": "not found"})

    def log_message(self, *args):
        pass


def serve(port=8765):
    """启动服务，返回 httpd 实例（port=0 时由系统分配空闲端口）。"""
    httpd = HTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


if __name__ == "__main__":
    srv = serve(8765)
    print("demo server on http://127.0.0.1:8765")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        srv.shutdown()
