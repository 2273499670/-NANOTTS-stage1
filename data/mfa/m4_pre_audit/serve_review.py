import os, re, json, mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

BASE = os.path.dirname(os.path.abspath(__file__))
WT = r"C:\Users\61522\RiderProjects\NANOTTS_preflight"
AUDIO_DIR = r"C:\Users\61522\RiderProjects\NANO_TTS\data\processed\wavs"
PORT = 8765
SAFE = re.compile(r"^[A-Za-z0-9_]+$")

class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print("[review] " + fmt % args)

    def _send(self, code, body, ctype="application/octet-stream", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if extra:
            for k, v in extra.items(): self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _file(self, path, ctype=None):
        if not os.path.isfile(path):
            return self._send(404, b"not found", "text/plain")
        size = os.path.getsize(path)
        ctype = ctype or mimetypes.guess_type(path)[0] or "application/octet-stream"
        rng = self.headers.get("Range")
        if rng and rng.startswith("bytes="):
            try:
                a, b = rng[6:].split("-", 1)
                start = int(a) if a else 0
                end = int(b) if b else size - 1
                end = min(end, size - 1)
                if start < 0 or start > end:
                    return self._send(416, b"bad range", "text/plain",
                                      {"Content-Range": f"bytes */{size}"})
                data = open(path, "rb").read()[start:end + 1]
                return self._send(206, data, ctype, {
                    "Content-Range": f"bytes {start}-{end}/{size}",
                    "Accept-Ranges": "bytes",
                })
            except Exception:
                pass
        with open(path, "rb") as f:
            data = f.read()
        self._send(200, data, ctype, {"Accept-Ranges": "bytes"})

    def do_HEAD(self): self.do_GET()

    def do_GET(self):
        p = urlparse(self.path).path
        if p in ("/", "/index.html"):
            return self._file(os.path.join(BASE, "alignment_review.html"), "text/html; charset=utf-8")
        if p == "/bundle":
            return self._file(os.path.join(BASE, "review_bundle.json"), "application/json; charset=utf-8")
        if p.startswith("/audio/"):
            name = p[len("/audio/"):]
            uid = name[:-4] if name.endswith(".wav") else name
            if not SAFE.match(uid):
                return self._send(400, b"bad id", "text/plain")
            return self._file(os.path.join(AUDIO_DIR, uid + ".wav"), "audio/wav")
        if p == "/health":
            return self._send(200, b"ok", "text/plain")
        return self._send(404, b"not found", "text/plain")

if __name__ == "__main__":
    print(f"Review server: http://127.0.0.1:{PORT}/")
    print(f"Audio dir: {AUDIO_DIR}")
    print("Ctrl+C to stop.")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
