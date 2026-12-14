"""Kleiner Helfer für die Startseite (läuft im Dockge-Stack „websites“ als Container „helfer“).

nginx reicht /_api/<pfad> hierher durch. Bisher:
  GET  /settings  -> gespeicherte Einstellungen (JSON-Objekt, {} wenn noch keine)
  PUT  /settings  -> Einstellungen speichern (JSON-Objekt, max. 256 KB)
  GET  /englisch  -> Lernfortschritt des Englischtrainers ({schlüssel: {…, t: zeit}}, {} wenn noch keiner)
  PUT  /englisch  -> Fortschritt zusammenführen: je Schlüssel gewinnt der neuere Stand (t), nichts wird gelöscht
  GET  /ha/stats?ids=sensor.a,sensor.b&days=30[&period=hour]
                  -> Tages- oder Stundenwerte (mean/min/max/state/change) aus der Langzeit-Statistik von Home Assistant.
                     Die gibt es nur über den WebSocket von HA, deshalb hier und nicht im nginx.
                     Braucht HA_TOKEN (und HA_URL, Standard http://192.168.178.131:8123).
  GET  /medien/youtube?ids=UC…,UC…   -> neueste Videos (RSS, ohne Shorts)
  GET  /medien/twitch?names=a,b      -> wer ist live (öffentliche Twitch-GQL wie bei Glance)
Daten liegen in /data (Ordner ./data im Stack). Der Code kommt per git aus dem Repo startseite;
ändert sich diese Datei, beendet sich der Helfer und Docker startet ihn mit dem neuen Code neu.
"""
import base64, json, os, re, socket, threading, time
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

DATA = os.environ.get("DATA_DIR", "/data")
SETTINGS = os.path.join(DATA, "settings.json")
ENGLISCH = os.path.join(DATA, "englisch.json")
MAX_BODY = 256 * 1024


def read_settings(pfad=SETTINGS):
    try:
        with open(pfad, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


SCHREIBEN = threading.Lock()  # zwei gleichzeitige PUTs dürfen sich die Temp-Datei nicht teilen


def write_settings(obj, pfad=SETTINGS):
    os.makedirs(DATA, exist_ok=True)
    tmp = pfad + ".neu"
    with SCHREIBEN:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
        os.replace(tmp, pfad)  # atomar: nie eine halbe Datei


ENGLISCH_LOCK = threading.Lock()  # lesen + zusammenführen + schreiben am Stück, sonst gehen Stände verloren


def englisch_merge(neu):
    """Fortschritt von einem Gerät übernehmen: je Schlüssel der neuere Stand, alte Schlüssel bleiben."""
    with ENGLISCH_LOCK:
        alt = read_settings(ENGLISCH)
        for k, v in neu.items():
            if isinstance(v, dict) and (k not in alt or (v.get("t") or 0) >= (alt[k].get("t") or 0)):
                alt[k] = v
        write_settings(alt, ENGLISCH)
        return alt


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
    if len(CACHE) > 200:  # nur gegen absichtlich viele verschiedene Anfragen; normal sind es ein paar Dutzend
        CACHE.clear()
    CACHE[key] = (time.time(), res)
    return res


# ---------- Medien: YouTube, Twitch (nur lesen, mit Cache) ----------
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
MEDIEN_CACHE = {}  # (art, schlüssel) -> (zeit, daten)
POOL = ThreadPoolExecutor(8)


def holen(url, daten=None, kopf=None, timeout=10):
    req = urllib.request.Request(url, data=daten, headers={"User-Agent": UA, **(kopf or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def gecacht(art, key, sekunden, fn):
    alt = MEDIEN_CACHE.get((art, key))
    if alt and time.time() - alt[0] < sekunden:
        return alt[1]
    try:
        wert = fn(key)
    except Exception:
        # lieber alte Daten als gar keine; ohne alte Daten 60 s warten statt den Dienst zu bestürmen
        MEDIEN_CACHE[(art, key)] = (time.time() - sekunden + 60, alt[1] if alt else None)
        return alt[1] if alt else None
    if len(MEDIEN_CACHE) > 500:
        MEDIEN_CACHE.clear()
    MEDIEN_CACHE[(art, key)] = (time.time(), wert)
    return wert


YT = {"a": "http://www.w3.org/2005/Atom", "m": "http://search.yahoo.com/mrss/"}


def youtube_kanal(cid):
    # UULF… = nur lange Videos (ohne Shorts), so macht es Glance auch
    xml = holen("https://www.youtube.com/feeds/videos.xml?playlist_id=UULF" + cid[2:])
    return youtube_parsen(xml)


def youtube_parsen(xml):
    root = ET.fromstring(xml)
    kanal = root.findtext("a:author/a:name", "", YT)
    out = []
    for e in root.findall("a:entry", YT):
        link = e.find("a:link", YT)
        thumb = e.find("m:group/m:thumbnail", YT)
        out.append({"titel": e.findtext("a:title", "", YT), "url": link.get("href") if link is not None else "",
                    "bild": thumb.get("url") if thumb is not None else "", "zeit": e.findtext("a:published", "", YT),
                    "kanal": kanal or e.findtext("a:author/a:name", "", YT)})
    return out


TWITCH_GQL = ('[{"operationName":"ChannelShell","variables":{"login":"%s"},"extensions":{"persistedQuery":{"version":1,'
              '"sha256Hash":"580ab410bcd0c1ad194224957ae2241e5d252b2c5173d8e0cce9d32d5bb14efe"}}},'
              '{"operationName":"StreamMetadata","variables":{"channelLogin":"%s"},"extensions":{"persistedQuery":{"version":1,'
              '"sha256Hash":"676ee2f834ede42eb4514cdb432b3134fefc12590080c9a2c9bb44a2a4a63266"}}}]')


def twitch_kanal(login):
    # shortcut: öffentliche Client-ID der Twitch-Website (wie Glance); bricht, wenn Twitch sie ändert
    antwort = json.loads(holen("https://gql.twitch.tv/gql", (TWITCH_GQL % (login, login)).encode(),
                               {"Client-ID": "kimne78kx3ncx6brgo4mv6wki5h1ko", "Content-Type": "application/json"}))
    return twitch_parsen(login, antwort)


def twitch_parsen(login, antwort):
    shell = meta = {}
    for teil in antwort:
        name = (teil.get("extensions") or {}).get("operationName")
        if name == "ChannelShell":
            shell = (teil.get("data") or {}).get("userOrError") or {}
        elif name == "StreamMetadata":
            meta = (teil.get("data") or {}).get("user") or {}
    r = {"login": login, "name": shell.get("displayName") or login, "bild": shell.get("profileImageURL") or "", "live": False}
    if shell.get("stream"):
        stream = meta.get("stream") or {}
        r.update(live=True, zuschauer=shell["stream"].get("viewersCount", 0),
                 titel=(meta.get("lastBroadcast") or {}).get("title") or "",
                 spiel=(stream.get("game") or {}).get("name") or "", seit=stream.get("createdAt") or "")
    return r


MEDIEN = {  # art -> (Parameter, Muster, Cache-Sekunden, Abruf)
    "youtube": ("ids", re.compile(r"^UC[\w-]{22}$"), 900, youtube_kanal),
    "twitch": ("names", re.compile(r"^[a-z0-9_]{2,25}$"), 120, twitch_kanal),
}


def medien(art, liste):
    _, _, sek, fn = MEDIEN[art]
    werte = list(POOL.map(lambda k: gecacht(art, k, sek, fn), liste))
    if art == "youtube":
        alle = [v for w in werte if w for v in w]
        return sorted(alle, key=lambda v: v["zeit"], reverse=True)[:30]
    return [w for w in werte if w]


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
        m = re.match(r"^/medien/(youtube|twitch)\?", self.path)
        if m:
            art = m.group(1)
            param, muster, _, _ = MEDIEN[art]
            liste = [x.strip() for x in parse_qs(urlsplit(self.path).query).get(param, [""])[0].split(",") if x.strip()]
            if art == "twitch":
                liste = [x.lower() for x in liste]
            if not liste or len(liste) > 30 or not all(muster.match(x) for x in liste):
                return self.send(400, {"fehler": f"{param} prüfen (max. 30)"})
            return self.send(200, medien(art, liste))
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
        if self.path == "/englisch":
            return self.send(200, read_settings(ENGLISCH))
        if self.path == "/ping":
            return self.send(200, {"ok": True})
        self.send(404, {"fehler": "unbekannt"})

    def do_PUT(self):
        if self.path not in ("/settings", "/englisch"):
            return self.send(404, {"fehler": "unbekannt"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        if not 0 < n <= MAX_BODY:
            return self.send(413, {"fehler": "zu groß oder leer"})
        try:
            obj = json.loads(self.rfile.read(n))
        except ValueError:
            return self.send(400, {"fehler": "kein JSON"})
        if not isinstance(obj, dict):
            return self.send(400, {"fehler": "JSON-Objekt erwartet"})
        if self.path == "/englisch":
            englisch_merge(obj)
        else:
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
