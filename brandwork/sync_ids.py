"""Snapshot / sync message ids between .grd files and .xtb translations.

Two modes:
  --save <file>   record {message_name: [ids...]} for every message in the
                  current .grd files (ordered, so duplicate names in
                  if/else branding branches stay paired by position).
  --sync <file> --apply
                  re-parse the .grd files, pair messages with the snapshot by
                  name+position, and rewrite old ids to new ids in every .xtb.

This keeps translations alive across ANY number of source-text edits.
"""

from _paths import SRC, GRIT
import glob
import json
import os
import re
import sys

sys.path.insert(0, GRIT)
from grit import grd_reader  # noqa: E402

FAMILIES = {
    "chrome": [
        os.path.join(SRC, "chrome/app/chromium_strings.grd"),
        os.path.join(SRC, "chrome/app/generated_resources.grd"),
    ],
    "components": None,   # filled in main()
    "ui": None,
    "omnibox": [os.path.join(SRC, "components/omnibox/resources/"
                                 "omnibox_pedal_synonyms.grd")],
}
GRDS = FAMILIES["chrome"]

BASE_DEFS = {
    "is_chromeos": False, "is_win": True, "is_linux": False,
    "is_macosx": False, "is_android": False, "is_fuchsia": False,
    "is_posix": False, "is_bsd": False, "chromeos": False, "win": True,
    "_google_chrome": False, "_is_chrome_for_testing_branded": False,
    "use_titlecase": False, "use_qualified_short_name": False,
}

def parse(path):
    defs = dict(BASE_DEFS)
    for _ in range(60):
        try:
            return grd_reader.Parse(path, defines=defs, target_platform="win32")
        except AssertionError as e:
            m = re.search(r"undefined Grit variable found: (\w+)", str(e))
            if not m:
                raise
            defs[m.group(1)] = False
    raise RuntimeError("could not parse " + path)

def current_ids():
    out = {}
    for path in GRDS:
        root = parse(path)
        for node in root:
            if getattr(node, "name", "") != "message":
                continue
            name = node.attrs.get("name")
            if not name:
                continue
            try:
                msg = node.clique.GetMessage()
            except AttributeError:
                continue
            out.setdefault(name, []).append(str(msg.GetId()))
    return out

def save(state_path):
    data = current_ids()
    json.dump(data, open(state_path, "w", encoding="utf-8"), indent=0)
    print(f"saved {len(data)} message names -> {state_path}")

def sync(state_path, apply, fam="chrome"):
    old = json.load(open(state_path, encoding="utf-8"))
    new = current_ids()
    remap = {}
    collisions = 0
    missing = 0
    for name, old_ids in old.items():
        new_ids = new.get(name)
        if not new_ids:
            missing += 1
            continue
        if len(new_ids) != len(old_ids):
            missing += 1
            continue
        for o, n in zip(old_ids, new_ids):
            if o == n:
                continue
            prev = remap.get(o)
            if prev is not None and prev != n:
                collisions += 1
                continue
            remap[o] = n
    print(f"remaps: {len(remap)}; skipped names: {missing}; "
          f"id collisions: {collisions}")

    xtb_glob = {
        "chrome": "chrome/app/resources/*.xtb",
        "components": "components/strings/*.xtb",
        "ui": "ui/strings/translations/*.xtb",
        "omnibox": "components/omnibox/resources/translations/*.xtb",
    }[fam]
    files = sorted(glob.glob(os.path.join(SRC, xtb_glob)))
    total = 0
    changed = 0
    for path in files:
        raw = open(path, encoding="utf-8").read()
        hits = [0]

        def repl(m, _h=hits):
            old_id = m.group(1)
            if old_id in remap:
                _h[0] += 1
                return '<translation id="%s"' % remap[old_id]
            return m.group(0)

        new_raw = re.sub(r'<translation id="(\d+)"', repl, raw)
        if hits[0]:
            changed += 1
            total += hits[0]
            if apply:
                open(path, "w", encoding="utf-8", newline="").write(new_raw)
    print(f"{'APPLIED' if apply else 'DRY-RUN'}: {total} ids in {changed} files")

def main():
    fam = next((a for a in sys.argv[1:] if a in FAMILIES), "chrome")
    if fam == "components":
        GRDS[:] = sorted(glob.glob(os.path.join(SRC, "components/*.grd")))
    elif fam == "ui":
        GRDS[:] = sorted(glob.glob(os.path.join(SRC, "ui/strings/*.grd")))
    elif fam != "chrome":
        GRDS[:] = list(FAMILIES[fam])
    if "--save" in sys.argv:
        save(sys.argv[sys.argv.index("--save") + 1])
    elif "--sync" in sys.argv:
        sync(sys.argv[sys.argv.index("--sync") + 1], "--apply" in sys.argv, fam)
    else:
        print(__doc__)

if __name__ == "__main__":
    main()
