"""Keep .xtb translation ids in sync when About-page source texts change.

grit derives a message id from a hash of the source text, so any edit to the
text invalidates the id and every translation silently falls back to English.

  save  <json>   dump {message name: id} for the messages we touch
  apply <json>   recompute ids from the edited .grd, build old->new map,
                 rewrite the ids in every .xtb of the same string family
"""

from _paths import SRC, GRIT
import glob
import json
import os
import re
import sys

sys.path.insert(0, GRIT)
from grit import grd_reader                       # noqa: E402

FAMILIES = {
    "chrome": (os.path.join(SRC, "chrome/app/chromium_strings.grd"),
               os.path.join(SRC, "chrome/app/resources/*.xtb")),
    "components": (os.path.join(SRC, "components/components_chromium_strings.grd"),
                   os.path.join(SRC, "components/strings/components_chromium_strings_*.xtb")),
}

TARGETS = {
    "chrome": ["IDS_ABOUT_VERSION_COMPANY_NAME", "IDS_ABOUT_VERSION_COPYRIGHT"],
    "components": ["IDS_VERSION_UI_LICENSE"],
}

BASE_DEFS = {
    "is_chromeos": False, "is_win": True, "is_linux": False,
    "is_macosx": False, "is_android": False, "is_fuchsia": False,
    "is_posix": False, "is_bsd": False, "chromeos": False, "win": True,
    "_google_chrome": False, "_is_chrome_for_testing_branded": False,
    "use_titlecase": False, "use_qualified_short_name": False,
    "is_desktop": True, "is_apple": False, "is_chromeos_ash": False,
    "is_chromeos_lacros": False, "enable_extensions": True,
}

def parse(path):
    defs = dict(BASE_DEFS)
    for _ in range(80):
        try:
            return grd_reader.Parse(path, defines=defs, target_platform="win32")
        except AssertionError as e:
            m = re.search(r"undefined Grit variable found: (\w+)", str(e))
            if not m:
                raise
            defs[m.group(1)] = False
    raise RuntimeError("could not parse " + path)

def ids(family):
    grd, _ = FAMILIES[family]
    root = parse(grd)
    found = {}
    for node in root:
        if getattr(node, "name", "") != "message":
            continue
        name = node.attrs.get("name")
        if name in TARGETS[family]:
            found[name] = str(node.clique.GetMessage().GetId())
    missing = [n for n in TARGETS[family] if n not in found]
    if missing:
        raise RuntimeError("missing messages: %s" % missing)
    return found

def main():
    mode, path = sys.argv[1], sys.argv[2]
    if mode == "save":
        data = {f: ids(f) for f in FAMILIES}
        json.dump(data, open(path, "w", encoding="utf-8"), indent=2)
        for f, pairs in data.items():
            for k, v in pairs.items():
                print("%-12s %-32s %s" % (f, k, v))
        return

    old = json.load(open(path, encoding="utf-8"))
    total = 0
    for family, olds in old.items():
        news = ids(family)
        _, pattern = FAMILIES[family]
        remap = {o: news[k] for k, o in olds.items() if news[k] != o}
        print("== %s\n   remap %s" % (family, remap))
        for xtb in sorted(glob.glob(pattern)):
            raw = open(xtb, encoding="utf-8").read()
            hits = [0]

            def repl(m, _hits=hits):
                if m.group(1) in remap:
                    _hits[0] += 1
                    return '<translation id="%s"' % remap[m.group(1)]
                return m.group(0)

            out = re.sub(r'<translation id="(\d+)"', repl, raw)
            if hits[0]:
                total += hits[0]
                open(xtb, "w", encoding="utf-8", newline="").write(out)
    print("rewrote %d translation ids" % total)

if __name__ == "__main__":
    main()
