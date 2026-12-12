"""Drop duplicate <translation> entries in .xtb files.

After the de-branding pass, several distinct messages collapse to the same
source text (e.g. "Google services" and "Chrome services" both become
"Slexion Browser services"), which means they share one message id. The .xtb
files then contain the same id twice and grit asserts
`(language, gender) not in self.clique`.

Keep the first entry for each id and delete the rest.
"""

from _paths import SRC
import glob
import os
import re
import sys

ENTRY = re.compile(r'<translation id="(\d+)"\s*/>|<translation id="(\d+)">.*?</translation>',
                   re.S)

def dedupe(path, apply):
    raw = open(path, encoding="utf-8").read()
    seen = {}
    drop = []
    for m in ENTRY.finditer(raw):
        tid = m.group(1) or m.group(2)
        if tid in seen:
            drop.append(m.span())
        else:
            seen[tid] = True
    if not drop:
        return 0
    out = []
    pos = 0
    for s, e in drop:
        out.append(raw[pos:s])
        pos = e
        # swallow the trailing newline/indent so no blank lines pile up
        if raw[pos:pos + 1] == "\n":
            pos += 1
    out.append(raw[pos:])
    new = "".join(out)
    if apply:
        open(path, "w", encoding="utf-8", newline="").write(new)
    return len(drop)

def main():
    apply = "--apply" in sys.argv
    files = sorted(glob.glob(os.path.join(SRC, "chrome/app/resources/*.xtb")))
    total = 0
    touched = 0
    for f in files:
        n = dedupe(f, apply)
        total += n
        if n:
            touched += 1
    print(f"{'APPLIED' if apply else 'DRY-RUN'}: removed {total} duplicate "
          f"entries in {touched} files")

if __name__ == "__main__":
    main()
