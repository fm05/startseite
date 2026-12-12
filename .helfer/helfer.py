"""Kleiner Helfer für die Startseite (läuft im Dockge-Stack „websites“ als Container „helfer“).

nginx reicht /_api/<pfad> hierher durch. Bisher:
  GET  /settings  -> gespeicherte Einstellungen (JSON-Objekt, {} wenn noch keine)
  PUT  /settings  -> Einstellungen speichern (JSON-Objekt, max. 256 KB)
Daten liegen in /data (Ordner ./data im Stack). Der Code kommt per git aus dem Repo startseite;
ändert sich diese Datei, beendet sich der Helfer und Docker startet ihn mit dem neuen Code neu.
"""
import json, os, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DATA = os.environ.get("DATA_DIR", "/data")
SETTINGS = os.path.join(DATA, "settings.json")
MAX_BODY = 256 * 1024


def read_settings():
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def write_settings(obj):
    os.makedirs(DATA, exist_ok=True)
    tmp = SETTINGS + ".neu"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, SETTINGS)  # atomar: nie eine halbe Datei


class Handler(BaseHTTPRequestHandler):
    def send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/settings":
            return self.send(200, read_settings())
        if self.path == "/ping":
            return self.send(200, {"ok": True})
        self.send(404, {"fehler": "unbekannt"})

    def do_PUT(self):
        if self.path != "/settings":
            return self.send(404, {"fehler": "unbekannt"})
        n = int(self.headers.get("Content-Length") or 0)
        if not 0 < n <= MAX_BODY:
            return self.send(413, {"fehler": "zu groß oder leer"})
        try:
            obj = json.loads(self.rfile.read(n))
        except ValueError:
            return self.send(400, {"fehler": "kein JSON"})
        if not isinstance(obj, dict):
            return self.send(400, {"fehler": "JSON-Objekt erwartet"})
        write_settings(obj)
        self.send(200, {"ok": True})

    def log_message(self, fmt, *args):
        pass


def neu_starten_bei_aenderung():
    start = os.path.getmtime(__file__)
    while True:
        time.sleep(5)
        try:
            if os.path.getmtime(__file__) != start:
                os._exit(0)
        except OSError:
            pass


if __name__ == "__main__":
    threading.Thread(target=neu_starten_bei_aenderung, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
