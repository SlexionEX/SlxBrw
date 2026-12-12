# -*- coding: utf-8 -*-
"""Targeted product-name rebrand for grd files.

Rules:
- NEVER touch XML comments (copyright headers stay intact).
- NEVER touch <translations> / <outputs> sections' file paths (filenames
  like chromium_strings_zh-CN.xtb stay - they are build plumbing).
- Inside <message> text bodies AND desc= attribute values, replace the
  product name "Chromium" -> "Slexion Browser", EXCEPT:
    * "The Chromium Authors"      (copyright attribution)
    * "ChromiumOS" / "Chromium OS" (separate OS product name)
    * "chromium.org" / "crbug" / "chromium-review"  (URLs / project refs)
    * "Chromium open source"       (license/legal context)
"""

import io, re, sys

FILES = [
    "chrome/app/chromium_strings.grd",
    "chrome/app/generated_resources.grd",
]

PROTECT = [
    "The Chromium Authors",
    "ChromiumOS",
    "Chromium OS",
    "chromium.org",
    "chromium-review",
    "crbug",
    "Chromium open source",
    "Chromium Project",
]
NAME = "Slexion Browser"


def protect_mask(chunk):
    """Return a bytearray mask: 1 = position must not be modified."""
    mask = bytearray(b"\0") * len(chunk)
    for p in PROTECT:
        start = 0
        while True:
            i = chunk.find(p, start)
            if i < 0:
                break
            for k in range(i, i + len(p)):
                mask[k] = 1
            start = i + len(p)
    return mask


def replace_outside_comments(text):
    """Replace Chromium -> NAME in text, never inside <!-- --> comments."""
    out = []
    pos = 0
    total = 0
    comment_re = re.compile(r"<!--.*?-->", re.S)
    for m in comment_re.finditer(text):
        seg = text[pos:m.start()]
        new, n = replace_in_segment(seg)
        total += n
        out.append(new)
        out.append(m.group(0))  # comment untouched
        pos = m.end()
    seg = text[pos:]
    new, n = replace_in_segment(seg)
    total += n
    out.append(new)
    return "".join(out), total


def replace_in_segment(seg):
    mask = protect_mask(seg)
    hits = [m.start() for m in re.finditer(r"Chromium", seg) if not mask[m.start()]]
    if not hits:
        return seg, 0
    out = []
    prev = 0
    for i in hits:
        out.append(seg[prev:i])
        out.append(NAME)
        prev = i + len("Chromium")
    out.append(seg[prev:])
    return "".join(out), len(hits)


def main():
    for path in FILES:
        with io.open(path, encoding="utf-8") as f:
            text = f.read()
        new, n = replace_outside_comments(text)
        with io.open(path, "w", encoding="utf-8", newline="") as f:
            f.write(new)
        print(f"{path}: replaced {n} occurrences")
    # final audit: remaining Chromium tokens
    for path in FILES:
        with io.open(path, encoding="utf-8") as f:
            t = f.read()
        comments = "".join(re.findall(r"<!--.*?-->", t, re.S))
        body = re.sub(r"<!--.*?-->", "", t, flags=re.S)
        print(f"[audit] {path}: remaining in body={body.count('Chromium')}, "
              f"in comments={comments.count('Chromium')} (comments must stay)")


if __name__ == "__main__":
    main()
