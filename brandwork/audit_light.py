"""Audit chrome:// pages for large light patches that break the dark theme.

Walks the light tree and shadow roots, and reports every element that covers a
significant part of the viewport yet paints a light background.

Usage: python audit_light.py [url ...]
"""
import json
import sys
import time
import urllib.request

import websocket

PORT = 9333

URLS = [
    "chrome://version",
    "chrome://chrome-urls",
    "chrome://credits",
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
    "chrome://webrtc-internals",
    "chrome://policy",
    "chrome://sync-internals",
    "chrome://signin-internals",
    "chrome://process-internals",
    "chrome://accessibility",
    "chrome://bluetooth-internals",
    "chrome://system",
    "chrome://crashes",
    "chrome://device-log",
    "chrome://net-export",
    "chrome://histograms",
    "chrome://traces-internals",
    "chrome://quota-internals",
    "chrome://indexeddb-internals",
    "chrome://serviceworker-internals",
    "chrome://web-app-internals",
    "chrome://notifications-internals",
]

AUDIT = r"""
(() => {
  const vw = innerWidth, vh = innerHeight;
  const lum = (c) => {
    const m = c.match(/rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)/);
    if (!m) return null;
    const a = m[4] === undefined ? 1 : parseFloat(m[4]);
    if (a < 0.35) return null;
    return (0.2126 * +m[1] + 0.7152 * +m[2] + 0.0722 * +m[3]) / 255;
  };
  const hits = [];
  const walk = (root, depth) => {
    if (depth > 6 || hits.length > 6) return;
    for (const el of root.children || []) {
      const tag = el.tagName;
      if (['SCRIPT', 'STYLE', 'LINK', 'META', 'HEAD', 'TITLE'].includes(tag)) continue;
      const r = el.getBoundingClientRect();
      if (r.width * r.height > vw * vh * 0.18) {
        const l = lum(getComputedStyle(el).backgroundColor || '');
        if (l !== null && l > 0.55) {
          hits.push((tag + '#' + (el.id || '-') + '.' + String(el.className || '-').slice(0, 30)) + ' lum=' + l.toFixed(2) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height));
        }
      }
      if (el.shadowRoot) walk(el.shadowRoot, depth + 1);
      walk(el, depth + 1);
    }
  };
  walk(document, 0);
  return JSON.stringify(hits.slice(0, 6));
})()
"""


def main():
    urls = sys.argv[1:] or URLS
    ver = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json/version" % PORT))
    ws = websocket.create_connection(ver["webSocketDebuggerUrl"], timeout=90)
    seq = [0]

    def browser(method, **params):
        seq[0] += 1
        mid = seq[0]
        ws.send(json.dumps({"id": mid, "method": method, "params": params}))
        while True:
            msg = json.loads(ws.recv())
            if msg.get("id") == mid:
                return msg.get("result", {})

    bad = 0
    for url in urls:
        tid = None
        try:
            tid = browser("Target.createTarget", url="about:blank")["targetId"]
            sid = browser("Target.attachToTarget", targetId=tid,
                          flatten=True)["sessionId"]
            state = {"n": 0}

            def sess(method, **params):
                state["n"] += 1
                mid = 10000 + state["n"]
                ws.send(json.dumps({"id": mid, "method": method,
                                    "params": params, "sessionId": sid}))
                while True:
                    msg = json.loads(ws.recv())
                    if msg.get("id") == mid:
                        return msg.get("result", {})

            sess("Page.enable")
            sess("Page.navigate", url=url)
            time.sleep(3.0)
            res = sess("Runtime.evaluate", expression=AUDIT, returnByValue=True)
            hits = json.loads(res.get("result", {}).get("value") or "[]")
            if hits:
                bad += 1
                print("LIGHT %s" % url)
                for h in hits:
                    print("      ", h)
            else:
                print("dark  %s" % url)
        except Exception as exc:  # noqa: BLE001
            print("ERR   %-40s %s" % (url, exc))
        finally:
            if tid:
                try:
                    browser("Target.closeTarget", targetId=tid)
                except Exception:  # noqa: BLE001
                    pass
    print("\n%d/%d pages with light patches" % (bad, len(urls)))


if __name__ == "__main__":
    main()
