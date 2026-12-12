"""Capture the current page state (no navigation), optionally after running JS."""
import base64
import json
import sys
import time
import urllib.request

import websocket

PORT = 9333
out = sys.argv[1]
js = sys.argv[2] if len(sys.argv) > 2 else ""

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
if js:
    call("Runtime.evaluate", expression=js, returnByValue=True)
    time.sleep(1.5)
shot = call("Page.captureScreenshot", format="png")
open(out, "wb").write(base64.b64decode(shot["data"]))
print("saved", out)
