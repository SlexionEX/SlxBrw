"""Probe every chrome:// page for the global Cyberpunk skin.

For each URL: open a background tab, navigate, read a few computed styles and
report whether the shared skin actually landed.

Usage: python verify_webui_skin.py [url ...]
"""
import json
import sys
import time
import urllib.request

import websocket

PORT = 9333

DEFAULT_URLS = [
    "chrome://version",
    "chrome://chrome-urls",
    "chrome://flags",
    "chrome://downloads",
    "chrome://history",
    "chrome://bookmarks",
    "chrome://extensions",
    "chrome://password-manager/passwords",
    "chrome://net-internals",
    "chrome://gpu",
    "chrome://histograms",
    "chrome://media-internals",
    "chrome://policy",
    "chrome://sync-internals",
    "chrome://signin-internals",
    "chrome://process-internals",
    "chrome://accessibility",
    "chrome://bluetooth-internals",
    "chrome://profile-internals",
    "chrome://tab-strip-internals",
]

PROBE = r"""
(() => {
  const h = document.documentElement;
  const cs = getComputedStyle(h);
  const b = document.body || h;
  const bs = getComputedStyle(b);
  return JSON.stringify({
    href: location.href,
    own: h.classList.contains('cp-skin-own'),
    scheme: cs.colorScheme,
    bgSize: cs.backgroundSize,
    bg: cs.backgroundColor,
    bodyColor: bs.color,
    skinned: (cs.backgroundSize || '').includes('44px')
  });
})()
"""


def main():
    urls = sys.argv[1:] or DEFAULT_URLS
    ver = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json/version" % PORT))
    ws = websocket.create_connection(ver["webSocketDebuggerUrl"], timeout=60)
    seq = [0]

    def browser(method, **params):
        seq[0] += 1
        mid = seq[0]
        ws.send(json.dumps({"id": mid, "method": method, "params": params}))
        while True:
            msg = json.loads(ws.recv())
            if msg.get("id") == mid:
                if "error" in msg:
                    raise SystemExit("%s -> %s" % (method, msg["error"]))
                return msg.get("result", {})

    ok = 0
    for url in urls:
        tid = None
        try:
            tid = browser("Target.createTarget", url="about:blank")["targetId"]
            sid = browser("Target.attachToTarget", targetId=tid, flatten=True)["sessionId"]
            state = {"n": 0}

            def sess(method, **params):
                state["n"] += 1
                mid = 10000 + state["n"]
                payload = {"id": mid, "method": method, "params": params,
                           "sessionId": sid}
                ws.send(json.dumps(payload))
                while True:
                    msg = json.loads(ws.recv())
                    if msg.get("id") == mid:
                        return msg.get("result", {})

            sess("Page.enable")
            sess("Page.navigate", url=url)
            time.sleep(2.6)
            res = sess("Runtime.evaluate", expression=PROBE, returnByValue=True)
            data = json.loads(res.get("result", {}).get("value") or "{}")
            flag = "OK " if data.get("skinned") else ("OWN" if data.get("own") else "MISS")
            if data.get("skinned"):
                ok += 1
            print("%s %-42s href=%s scheme=%s bg=%s text=%s" % (
                flag,
                url,
                (data.get("href") or "")[:44],
                data.get("scheme"),
                data.get("bg"),
                data.get("bodyColor"),
            ))
        except Exception as exc:  # noqa: BLE001
            print("ERR %-42s %s" % (url, exc))
        finally:
            if tid:
                try:
                    browser("Target.closeTarget", targetId=tid)
                except Exception:  # noqa: BLE001
                    pass
    print("\nskinned %d/%d" % (ok, len(urls)))


if __name__ == "__main__":
    main()
