"""Selbsttest: python3 .helfer/test_helfer.py [leerer-ordner]  (ohne Angabe: neuer Ordner unter /tmp)"""
import json, os, subprocess, tempfile, time, urllib.request, sys
# Parser mit Beispielantworten (Aufbau wie die echten Antworten von YouTube, Twitch)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import helfer
yt = helfer.youtube_parsen(b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/" xmlns="http://www.w3.org/2005/Atom">
 <title>Uploads</title><author><name>Veritasium</name><uri>https://www.youtube.com/channel/UCHnyfMqiRRG1u-2MsSQLbXA</uri></author>
 <entry><yt:videoId>abc</yt:videoId><title>Warum &amp; wie</title><link rel="alternate" href="https://www.youtube.com/watch?v=abc"/>
  <published>2026-12-10T15:00:00+00:00</published>
  <media:group><media:title>x</media:title><media:thumbnail url="https://i1.ytimg.com/vi/abc/hqdefault.jpg" width="480" height="360"/></media:group></entry>
</feed>""")
assert yt == [{"titel": "Warum & wie", "url": "https://www.youtube.com/watch?v=abc", "bild": "https://i1.ytimg.com/vi/abc/hqdefault.jpg",
               "zeit": "2026-12-10T15:00:00+00:00", "kanal": "Veritasium"}], yt
tw = helfer.twitch_parsen("papaplatte", [
    {"data": {"userOrError": {"__typename": "User", "displayName": "Papaplatte", "profileImageURL": "https://x/a.png", "stream": {"viewersCount": 12000}}},
     "extensions": {"operationName": "ChannelShell"}},
    {"data": {"user": {"stream": {"createdAt": "2026-12-12T18:00:00Z", "game": {"name": "Just Chatting"}}, "lastBroadcast": {"title": "Hallo"}}},
     "extensions": {"operationName": "StreamMetadata"}}])
assert tw["live"] and tw["zuschauer"] == 12000 and tw["spiel"] == "Just Chatting" and tw["titel"] == "Hallo", tw
off = helfer.twitch_parsen("zarbex", [{"data": {"userOrError": {"displayName": "Zarbex", "stream": None}}, "extensions": {"operationName": "ChannelShell"}},
                                      {"data": {"user": {"stream": None}}, "extensions": {"operationName": "StreamMetadata"}}])
assert off["live"] is False and off["name"] == "Zarbex", off

ORDNER = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
env = dict(os.environ, DATA_DIR=ORDNER, HA_TOKEN="", HA_URL="http://127.0.0.1:9")
p = subprocess.Popen([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "helfer.py")], env=env)
time.sleep(0.8)
def req(m, body=None, pfad="/settings"):
    r = urllib.request.Request("http://127.0.0.1:8000" + pfad, method=m, data=body)
    try:
        with urllib.request.urlopen(r) as x: return x.status, json.loads(x.read())
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read())
try:
    assert req("GET") == (200, {}), req("GET")
    assert req("PUT", b'{"a":1,"\xc3\xa4":"\xc3\xbc"}')[0] == 200
    assert req("GET") == (200, {"a": 1, "ä": "ü"})
    assert req("PUT", b"[1]")[0] == 400
    assert req("PUT", b"kaputt")[0] == 400
    assert req("PUT", b"x" * (256*1024+1))[0] == 413
    kaputt = urllib.request.Request("http://127.0.0.1:8000/settings", method="PUT", data=b"{}", headers={"Content-Length": "abc"})
    try: urllib.request.urlopen(kaputt); assert False, "kaputte Länge muss abgelehnt werden"
    except urllib.error.HTTPError as e: assert e.code == 413, e.code
    assert req("GET")[1] == {"a": 1, "ä": "ü"}, "kaputter PUT darf nichts überschreiben"
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(8) as ex:
        codes = list(ex.map(lambda i: req("PUT", json.dumps({"i": i, "x": "y" * 50000}).encode())[0], range(16)))
    assert codes == [200] * 16, codes
    assert req("GET")[1]["x"] == "y" * 50000, "gleichzeitige PUTs: Datei muss heil bleiben"
    # Englischtrainer: zusammenführen, neuerer Stand gewinnt, nichts geht verloren
    E = "/englisch"
    assert req("GET", pfad=E) == (200, {})
    assert req("PUT", b'{"v1":{"b":2,"t":10},"v2":{"b":1,"t":5}}', E)[0] == 200
    assert req("PUT", b'{"v1":{"b":0,"t":3},"v3":{"b":4,"t":7}}', E)[0] == 200  # altes Gerät: v1 bleibt
    assert req("PUT", b'{"v2":{"b":3,"t":9}}', E)[0] == 200
    assert req("GET", pfad=E)[1] == {"v1": {"b": 2, "t": 10}, "v2": {"b": 3, "t": 9}, "v3": {"b": 4, "t": 7}}, req("GET", pfad=E)
    assert req("PUT", b"[1]", E)[0] == 400
    assert req("GET")[1]["x"] == "y" * 50000, "Englisch darf die Einstellungen nicht anfassen"
    assert req("GET", pfad="/ha/stats?ids=sensor.a&days=0")[0] == 400
    assert req("GET", pfad="/ha/stats?ids=light.a&days=7")[0] == 400
    assert req("GET", pfad="/ha/stats?ids=sensor.a;x&days=7")[0] == 400
    assert req("GET", pfad="/ha/stats?ids=sensor.a&days=200&period=hour")[0] == 400
    assert req("GET", pfad="/ha/stats?ids=sensor.a&days=7&period=woche")[0] == 400
    assert req("GET", pfad="/ha/stats?ids=sensor.a&days=7&period=hour")[0] == 401
    assert req("GET", pfad="/ha/stats?ids=sensor.a&days=7")[0] == 401, "ohne Token: 401"
    assert req("GET", pfad="/medien/youtube?ids=@kanal")[0] == 400
    assert req("GET", pfad="/medien/twitch?names=")[0] == 400
    assert req("GET", pfad="/medien/markt?symbols=BTC-USD")[0] == 404, "Börse ist raus"
    assert req("GET", pfad="/medien/twitch?names=" + ",".join(["a1"] * 31))[0] == 400
    print("helfer ok")
finally:
    p.terminate()
