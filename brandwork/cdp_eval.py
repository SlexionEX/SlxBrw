"""Evaluate a JS expression in the debugged page over CDP."""
import json
import sys
import urllib.request

import websocket

PORT = 9333
expr = sys.argv[1]

targets = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json/list" % PORT))
pages = [t for t in targets if t.get("type") == "page"]
_pref = [t for t in pages if "settings" in t.get("url", "")]
if _pref:
    pages = _pref
ws = websocket.create_connection(pages[0]["webSocketDebuggerUrl"], timeout=30)


def call(method, **params):
    ws.send(json.dumps({"id": 1, "method": method, "params": params}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get("id") == 1:
            return msg


res = call("Runtime.evaluate",
           expression=expr,
           returnByValue=True,
           awaitPromise=True,
           userGesture=True)
print(json.dumps(res.get("result", res), ensure_ascii=False, indent=2)[:4000])
