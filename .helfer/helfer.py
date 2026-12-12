"""Kleiner Helfer für die Startseite (läuft im Dockge-Stack „websites“ als Container „helfer“).

nginx reicht /_api/<pfad> hierher durch. Bisher:
  GET  /settings  -> gespeicherte Einstellungen (JSON-Objekt, {} wenn noch keine)
  PUT  /settings  -> Einstellungen speichern (JSON-Objekt, max. 256 KB)
  GET  /ha/stats?ids=sensor.a,sensor.b&days=30[&period=hour]
                  -> Tages- oder Stundenwerte (mean/min/max/state/change) aus der Langzeit-Statistik von Home Assistant.
                     Die gibt es nur über den WebSocket von HA, deshalb hier und nicht im nginx.
                     Braucht HA_TOKEN (und HA_URL, Standard http://192.168.178.131:8123).
Daten liegen in /data (Ordner ./data im Stack). Der Code kommt per git aus dem Repo startseite;
ändert sich diese Datei, beendet sich der Helfer und Docker startet ihn mit dem neuen Code neu.
"""
import base64, json, os, re, socket, threading, time
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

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


# ---------- Home Assistant: Langzeit-Statistik über den WebSocket (nur lesen) ----------
HA_URL = os.environ.get("HA_URL", "http://192.168.178.131:8123")
ID_OK = re.compile(r"^sensor\.[a-z0-9_]+$")
CACHE = {}  # (ids, days) -> (zeit, daten)


def ws_anfrage(url, token, nachricht, timeout=20):
    """Minimaler WebSocket-Client (RFC 6455, nur Text): anmelden, eine Anfrage, Antwort zurück."""
    u = urlsplit(url)
    sock = socket.create_connection((u.hostname, u.port or 80), timeout=timeout)
    try:
        key = base64.b64encode(os.urandom(16)).decode()
        sock.sendall((f"GET /api/websocket HTTP/1.1\r\nHost: {u.netloc}\r\nUpgrade: websocket\r\n"
                      f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        f = sock.makefile("rb")
        if b" 101 " not in f.readline():
            raise OSError("kein WebSocket")
        while f.readline() not in (b"\r\n", b""):
            pass

        def senden(obj, op=0x1):
            data = json.dumps(obj).encode() if op == 0x1 else obj
            n, kopf = len(data), bytearray([0x80 | op])
            if n < 126:
                kopf.append(0x80 | n)
            elif n < 65536:
                kopf.append(0x80 | 126); kopf += n.to_bytes(2, "big")
            else:
                kopf.append(0x80 | 127); kopf += n.to_bytes(8, "big")
            maske = os.urandom(4)
            sock.sendall(bytes(kopf) + maske + bytes(b ^ maske[i % 4] for i, b in enumerate(data)))

        def lesen(n):
            b = f.read(n)
            if len(b) != n:
                raise OSError("Verbindung zu")
            return b

        def empfangen():
            teile = b""
            while True:
                b1, b2 = lesen(2)
                n = b2 & 0x7F
                if n == 126:
                    n = int.from_bytes(lesen(2), "big")
                elif n == 127:
                    n = int.from_bytes(lesen(8), "big")
                maske = lesen(4) if b2 & 0x80 else None
                daten = lesen(n)
                if maske:
                    daten = bytes(b ^ maske[i % 4] for i, b in enumerate(daten))
                op = b1 & 0x0F
                if op == 0x9:          # ping -> pong
                    senden(daten, 0xA); continue
                if op == 0x8:
                    raise OSError("geschlossen")
                if op in (0x1, 0x0):
                    teile += daten
                    if b1 & 0x80:
                        return json.loads(teile)

        if empfangen().get("type") != "auth_required":
            raise OSError("unerwartet")
        senden({"type": "auth", "access_token": token})
        if empfangen().get("type") != "auth_ok":
            raise PermissionError("Token abgelehnt")
        senden({"id": 1, **nachricht})
        while True:
            m = empfangen()
            if m.get("id") == 1:
                if not m.get("success"):
                    raise OSError(str(m.get("error")))
                return m["result"]
    finally:
        sock.close()


def ha_stats(ids, days, period="day"):
    key = (tuple(ids), days, period)
    if key in CACHE and time.time() - CACHE[key][0] < 600:
        return CACHE[key][1]
    token = os.environ.get("HA_TOKEN", "")
    if not token:
        raise PermissionError("HA_TOKEN fehlt")
    start = (datetime.now(timezone.utc) - timedelta(days=days)).replace(microsecond=0).isoformat()
    res = ws_anfrage(HA_URL, token, {"type": "recorder/statistics_during_period", "start_time": start,
                                     "statistic_ids": ids, "period": period,
                                     "types": ["mean", "state"] if period == "hour" else ["mean", "min", "max", "state", "change"]})
    CACHE[key] = (time.time(), res)
    return res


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
        if self.path.startswith("/ha/stats?"):
            q = parse_qs(urlsplit(self.path).query)
            ids = [i for i in (q.get("ids", [""])[0]).split(",") if i]
            try:
                days = int(q.get("days", ["30"])[0])
            except ValueError:
                days = 0
            period = q.get("period", ["day"])[0]
            if (not ids or len(ids) > 40 or not all(ID_OK.match(i) for i in ids) or period not in ("day", "hour")
                    or not 1 <= days <= (120 if period == "hour" else 400)):
                return self.send(400, {"fehler": "ids (sensor.…, max. 40), period (day/hour) und days (bis 400, stündlich bis 120) prüfen"})
            try:
                return self.send(200, ha_stats(ids, days, period))
            except PermissionError as e:
                return self.send(401, {"fehler": str(e)})
            except (OSError, ValueError) as e:
                return self.send(502, {"fehler": "Home Assistant: " + str(e)})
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
