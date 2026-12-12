"""Sync .xtb translation ids after message texts changed.

grit derives a message id from a fingerprint of the source text, so editing the
text invalidates the id and every translation silently falls back to English.

Strategy: for each message in the *current* .grd, reverse the rename
("Slexion Browser" -> "Chromium") on the presentable content to reconstruct the
original text, recompute the original id with grit's own hash, and pair it with
the message's current id. Then rewrite the ids in all .xtb files.

Verified against a known pair: IDS_SETTINGS_ABOUT_PROGRAM
  "About Chromium" -> 1185134272377778587 (matches the id used in the xtb files)
"""

from _paths import SRC, GRIT
import glob
import os
import re
import sys

sys.path.insert(0, GRIT)
from grit import grd_reader                       # noqa: E402
from grit.extern import tclib                     # noqa: E402

NAME = "Slexion Browser"
ORIG = "Chromium"

GRDS = [
    os.path.join(SRC, "chrome/app/chromium_strings.grd"),
    os.path.join(SRC, "chrome/app/generated_resources.grd"),
]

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

def collect():
    """Return (old_id -> new_id) plus stats."""
    pairs = {}          # old -> set(new)
    changed_msgs = 0
    for path in GRDS:
        root = parse(path)
        for node in root:
            if getattr(node, "name", "") != "message":
                continue
            try:
                msg = node.clique.GetMessage()
            except AttributeError:
                continue
            new_id = msg.GetId()
            pres = msg.GetPresentableContent()
            if NAME not in pres:
                continue
            changed_msgs += 1
            old_id = tclib.GenerateMessageId(
                pres.replace(NAME, ORIG), msg.GetMeaning())
            pairs.setdefault(str(old_id), set()).add(str(new_id))
    remap = {}
    ambiguous = 0
    for old, news in pairs.items():
        if len(news) == 1:
            new = next(iter(news))
            if new != old:
                remap[old] = new
        else:
            ambiguous += 1
    print(f"messages with new name: {changed_msgs}; "
          f"id remaps: {len(remap)}; ambiguous skipped: {ambiguous}")
    return remap

def main():
    apply = "--apply" in sys.argv
    remap = collect()
    files = sorted(glob.glob(os.path.join(SRC, "chrome/app/resources/*.xtb")))
    total = 0
    changed_files = 0
    for path in files:
        raw = open(path, encoding="utf-8").read()
        hits = [0]

        def repl(m, _hits=hits):
            old = m.group(1)
            if old in remap:
                _hits[0] += 1
                return '<translation id="%s"' % remap[old]
            return m.group(0)

        new_raw = re.sub(r'<translation id="(\d+)"', repl, raw)
        if hits[0]:
            changed_files += 1
            total += hits[0]
            if apply:
                open(path, "w", encoding="utf-8", newline="").write(new_raw)
    print(f"{'APPLIED' if apply else 'DRY-RUN'}: {total} ids in "
          f"{changed_files} files")

if __name__ == "__main__":
    main()
