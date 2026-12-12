"""Selbsttest: python3 .helfer/test_helfer.py /tmp/irgendein-leerer-ordner"""
import json, os, subprocess, time, urllib.request, sys
env = dict(os.environ, DATA_DIR=sys.argv[1], HA_TOKEN="", HA_URL="http://127.0.0.1:9")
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
    assert req("GET")[1] == {"a": 1, "ä": "ü"}, "kaputter PUT darf nichts überschreiben"
    assert req("GET", pfad="/ha/stats?ids=sensor.a&days=0")[0] == 400
    assert req("GET", pfad="/ha/stats?ids=light.a&days=7")[0] == 400
    assert req("GET", pfad="/ha/stats?ids=sensor.a;x&days=7")[0] == 400
    assert req("GET", pfad="/ha/stats?ids=sensor.a&days=200&period=hour")[0] == 400
    assert req("GET", pfad="/ha/stats?ids=sensor.a&days=7&period=woche")[0] == 400
    assert req("GET", pfad="/ha/stats?ids=sensor.a&days=7&period=hour")[0] == 401
    assert req("GET", pfad="/ha/stats?ids=sensor.a&days=7")[0] == 401, "ohne Token: 401"
    print("helfer ok")
finally:
    p.terminate()
