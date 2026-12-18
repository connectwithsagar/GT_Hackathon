"""WSGI demo. Run python -m src.app; no database or third-party APIs required."""
import json
import os
from pathlib import Path
from wsgiref.simple_server import make_server
from src.app_logic import load_catalog, recommend, CITIES, CATEGORIES

CATALOG = load_catalog()
STATIC = Path(__file__).resolve().parent / "ui/static"
FILES = {"/": ("index.html", "text/html; charset=utf-8"), "/app.js": ("app.js", "text/javascript; charset=utf-8"),
         "/styles.css": ("styles.css", "text/css; charset=utf-8")}
HEADERS = [("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
           ("Referrer-Policy", "no-referrer"), ("Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")]


def response(start, status, data, content_type="application/json; charset=utf-8"):
    raw = json.dumps(data, ensure_ascii=False).encode("utf-8") if content_type.startswith("application/json") else data
    start(status, [("Content-Type", content_type), ("Content-Length", str(len(raw))), *HEADERS])
    return [raw]


def application(env, start):
    path, method = env.get("PATH_INFO", ""), env.get("REQUEST_METHOD", "GET")
    if path == "/health" and method == "GET":
        return response(start, "200 OK", {"status": "ok"})
    if path in FILES and method == "GET":
        filename, content_type = FILES[path]
        return response(start, "200 OK", (STATIC / filename).read_bytes(), content_type)
    if path == "/api/catalog" and method == "GET":
        return response(start, "200 OK", {"products": CATALOG, "cities": CITIES, "categories": CATEGORIES})
    if path == "/api/recommend" and method == "POST":
        if env.get("CONTENT_TYPE", "").split(";")[0].strip().lower() != "application/json":
            return response(start, "415 Unsupported Media Type", {"message": "Send JSON."})
        try:
            length = int(env.get("CONTENT_LENGTH") or "0")
            if not 0 < length <= 8192:
                return response(start, "413 Payload Too Large", {"message": "Invalid request size."})
            body = env["wsgi.input"].read(length)
            payload = json.loads(body)
            return response(start, "200 OK", recommend(payload, CATALOG))
        except (ValueError, UnicodeError, TypeError, RecursionError):
            return response(start, "400 Bad Request", {"message": "Check your context selections and request."})
    if path in {*FILES, "/health", "/api/catalog", "/api/recommend"}:
        return response(start, "405 Method Not Allowed", {"message": "Unsupported method."})
    return response(start, "404 Not Found", {"message": "Not found."})


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "7860"))
    with make_server(host, port, application) as server:
        print(f"ContextRetail demo: http://{host}:{port}", flush=True)
        server.serve_forever()
