"""API tai mèo cho MeowLens - chỉ dùng thư viện chuẩn của Python (không cần pip).
Chạy:  python server.py            (mặc định cổng 8000)
Endpoint:
  GET /api/ears               -> danh sách tất cả mẫu (có link ảnh + thumbnail)
  GET /api/ears?tag=pink      -> lọc theo tag
  GET /api/ears/{id}          -> chi tiết 1 mẫu, ví dụ /api/ears/classic_black
  GET /static/ears/<file>     -> ảnh PNG đầy đủ 800x400
  GET /static/thumbs/<file>   -> ảnh nhỏ 240x120
"""
import json, os, sys, mimetypes
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote

ROOT = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(ROOT, "ears_meta.json"), encoding="utf-8") as f:
    EARS = json.load(f)

def public(base, e):
    return {**e,
            "imageUrl": f"{base}/static/ears/{e['file']}",
            "thumbUrl": f"{base}/static/thumbs/{e['file']}"}

class Handler(BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path); path = unquote(u.path).rstrip("/") or "/"
        base = f"http://{self.headers.get('Host', 'localhost')}"
        if path == "/api/ears":
            q = parse_qs(u.query).get("tag", [None])[0]
            items = [e for e in EARS if not q or q in e["tags"]]
            return self._json({"count": len(items), "ears": [public(base, e) for e in items]})
        if path.startswith("/api/ears/"):
            eid = path.rsplit("/", 1)[1]
            e = next((e for e in EARS if e["id"] == eid), None)
            return self._json(public(base, e)) if e else self._json({"error": "not found"}, 404)
        if path.startswith("/static/"):
            docs = os.path.join(ROOT, "docs")
            fp = os.path.normpath(os.path.join(docs, path[len("/static/"):]))
            if fp.startswith(docs) and os.path.isfile(fp):
                data = open(fp, "rb").read()
                self.send_response(200)
                self.send_header("Content-Type", mimetypes.guess_type(fp)[0] or "application/octet-stream")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "public, max-age=86400")
                self.end_headers(); self.wfile.write(data); return
        self._json({"error": "not found"}, 404)

    def log_message(self, fmt, *a):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % a))

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"MeowLens ears API: http://0.0.0.0:{port}/api/ears")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
