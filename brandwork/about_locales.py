"""Align the company / copyright translations of every locale with the new brand."""

from _paths import SRC
import glob
import io
import re

COPYRIGHT_ID = "9062651269778437861"
COMPANY_ID = "6626994598554337797"

changed = 0
for path in sorted(glob.glob(SRC + r"\chrome\app\resources\chromium_strings_*.xtb")):
    raw = io.open(path, encoding="utf-8").read()
    orig = raw
    raw = re.sub(
        r'(<translation id="%s">)The Chromium Authors(</translation>)' % COMPANY_ID,
        r"\1Slexion\2", raw)
    raw = re.sub(
        r'(<translation id="%s">)(.*?)The Chromium Authors' % COPYRIGHT_ID,
        r"\1\2Slexion Authors", raw, flags=re.S)
    if raw != orig:
        io.open(path, "w", encoding="utf-8", newline="").write(raw)
        changed += 1
print("updated %d locale files" % changed)
