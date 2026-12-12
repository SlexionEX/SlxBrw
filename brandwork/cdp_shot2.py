"""Navigate a chrome:// page, optionally run JS (e.g. to scroll), then capture.

Usage: python cdp_shot2.py <url> <out.png> [js] [wait_seconds]
"""
import base64
import json
import sys
import time
import urllib.request

import websocket

PORT = 9333
url = sys.argv[1]
out = sys.argv[2]
js = sys.argv[3] if len(sys.argv) > 3 else ""
wait = float(sys.argv[4]) if len(sys.argv) > 4 else 6.0

targets = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json/list" % PORT))
pages = [t for t in targets if t.get("type") == "page"]
_pref = [t for t in pages if "settings" in t.get("url", "")]
if _pref:
    pages = _pref
ws = websocket.create_connection(pages[0]["webSocketDebuggerUrl"], timeout=60)
seq = [0]


def call(method, **params):
    seq[0] += 1
    ws.send(json.dumps({"id": seq[0], "method": method, "params": params}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get("id") == seq[0]:
            if "error" in msg:
                raise SystemExit("%s -> %s" % (method, msg["error"]))
            return msg.get("result", {})


call("Page.enable")
call("Page.navigate", url=url)
time.sleep(wait)
if js:
    res = call("Runtime.evaluate", expression=js, returnByValue=True)
    print("eval:", json.dumps(res.get("result", {}).get("value"),
                              ensure_ascii=False)[:400])
    time.sleep(1.2)
shot = call("Page.captureScreenshot", format="png")
open(out, "wb").write(base64.b64decode(shot["data"]))
print("saved", out)
