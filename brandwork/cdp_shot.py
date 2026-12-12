"""Grab a screenshot of a chrome:// page over the DevTools protocol."""
import os
import base64
import json
import sys
import time
import urllib.request

import websocket

PORT = 9333
url = sys.argv[1] if len(sys.argv) > 1 else "chrome://settings/appearance"
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
    os.path.dirname(os.path.abspath(__file__)), 'shot.png')
targets = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json/list" % PORT))
pages = [t for t in targets if t.get("type") == "page"]
if not pages:
    raise SystemExit("no page target: %s" % targets)
ws = websocket.create_connection(pages[0]["webSocketDebuggerUrl"], timeout=30)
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
time.sleep(6)
shot = call("Page.captureScreenshot", format="png")
open(out, "wb").write(base64.b64decode(shot["data"]))
print("saved", out)
