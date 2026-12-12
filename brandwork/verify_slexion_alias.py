"""Verify that slexion:// URLs are rewritten to chrome:// and still load."""
import json
import sys
import time
import urllib.request

import websocket

PORT = 9333
COUNT = [0]


def open_browser_ws():
    ver = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json/version" % PORT))
    return websocket.create_connection(ver["webSocketDebuggerUrl"], timeout=40)


WS = open_browser_ws()


def send(method, session_id=None, **params):
    COUNT[0] += 1
    mid = COUNT[0]
    payload = {"id": mid, "method": method, "params": params}
    if session_id:
        payload["sessionId"] = session_id
    WS.send(json.dumps(payload))
    while True:
        msg = json.loads(WS.recv())
        if msg.get("id") == mid:
            return msg


def probe(url, wait=3.0):
    res = send("Target.createTarget", url=url)
    tid = res["result"]["targetId"]
    time.sleep(wait)
    sid = send("Target.attachToTarget", targetId=tid, flatten=True)["result"]["sessionId"]

    def ev(expr):
        r = send("Runtime.evaluate", session_id=sid, expression=expr,
                 returnByValue=True, awaitPromise=True)
        return r.get("result", {}).get("result", {}).get("value")

    out = {
        "input": url,
        "location": ev("location.href"),
        "origin": ev("location.origin"),
        "title": ev("document.title"),
        "body_len": ev("document.body ? document.body.innerHTML.length : -1"),
    }
    send("Target.closeTarget", targetId=tid)
    return out


if __name__ == "__main__":
    cases = sys.argv[1:] or [
        "slexion://settings",
        "slexion://version",
        "slexion://settings/appearance",
        "slexion:settings",
        "slexion://history",
        "chrome://settings",
    ]
    for url in cases:
        try:
            print(json.dumps(probe(url), ensure_ascii=False))
        except Exception as exc:  # noqa: BLE001
            print(json.dumps({"input": url, "error": repr(exc)}, ensure_ascii=False))
