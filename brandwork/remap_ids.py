"""Remap .xtb translation ids after message texts changed.

grit computes a translation id as a fingerprint of the message text, so any
text edit invalidates the id and the translation silently falls back to
English. This script parses the pre-change and post-change .grd, pairs
messages by name, and rewrites the ids in every .xtb file.
"""

from _paths import SRC, GRIT, OLD_DIR
import glob
import os
import re
import sys

sys.path.insert(0, GRIT)
from grit import grd_reader  # noqa: E402

BASE_DEFS = {
    "is_chromeos": False, "is_win": True, "is_linux": False,
    "is_macosx": False, "is_android": False, "is_fuchsia": False,
    "is_posix": False, "is_bsd": False, "chromeos": False, "win": True,
    "_google_chrome": False, "_is_chrome_for_testing_branded": False,
    "use_titlecase": False, "use_qualified_short_name": False,
    "enable_pdf": False, "enable_extensions_core": False,
    "enable_extensions": False, "toolkit_views": False,
}

def parse_ids(path):
    """Return {message_name: id} for a .grd, auto-adding missing defines."""
    defs = dict(BASE_DEFS)
    for _ in range(40):
        try:
            root = grd_reader.Parse(path, defines=defs, target_platform="win32")
            break
        except AssertionError as e:
            m = re.search(r"undefined Grit variable found: (\w+)", str(e))
            if not m:
                raise
            defs[m.group(1)] = False
    else:
        raise RuntimeError("could not parse " + path)

    out = {}
    for node in root:
        if getattr(node, "name", "") != "message":
            continue
        name = node.attrs.get("name")
        clique = getattr(node, "clique", None)
        if not name or clique is None:
            continue
        try:
            out[name] = clique.message.GetId()
        except AttributeError:
            out[name] = clique.GetMessage().GetId()
    return out

def main():
    apply = "--apply" in sys.argv
    pairs = [
        (os.path.join(OLD_DIR, "chromium_strings.grd"),
         os.path.join(SRC, "chrome/app/chromium_strings.grd")),
    ]

    old_ids, new_ids = {}, {}
    for old_p, new_p in pairs:
        old_ids.update(parse_ids(old_p))
        new_ids.update(parse_ids(new_p))

    # Build old -> new id mapping, skipping ambiguous collisions.
    old_to_new = {}
    for name, old_id in old_ids.items():
        new_id = new_ids.get(name)
        if new_id and old_id != new_id:
            old_to_new.setdefault(old_id, set()).add(new_id)
    remap = {o: list(n)[0] for o, n in old_to_new.items() if len(n) == 1}
    print(f"messages: old={len(old_ids)} new={len(new_ids)} "
          f"changed ids={len(remap)}")

    targets = sorted(glob.glob(os.path.join(SRC, "chrome/app/resources/*.xtb")))
    files_changed = 0
    total = 0
    for path in targets:
        raw = open(path, encoding="utf-8").read()
        hits = [0]

        def repl(m):
            old = m.group(1)
            if old in remap:
                hits[0] += 1
                return '<translation id="%s"' % remap[old]
            return m.group(0)

        new_raw = re.sub(r'<translation id="(\d+)"', repl, raw)
        if hits[0]:
            files_changed += 1
            total += hits[0]
            if apply:
                open(path, "w", encoding="utf-8", newline="").write(new_raw)
    print(f"{'APPLIED' if apply else 'DRY-RUN'}: {total} ids in {files_changed} files")

if __name__ == "__main__":
    main()
