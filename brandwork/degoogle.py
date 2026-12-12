"""Strip Google / Chrome branding from user-visible strings.

Rules (applied only inside text nodes, never to tags, attributes, comments or
message names):

    Google Chrome for Testing -> Slexion Browser
    Google Chrome             -> Slexion Browser
    Google                    -> Slexion Browser   (proper noun -> proper noun,
                                                     so grammar survives in every
                                                     language)
    Chrome                    -> Slexion Browser   (Chromebook / ChromeOS /
                                                     Chrome OS are preserved)

Lower-case "chrome" (URLs such as chrome://settings, file names) is never
touched, and neither are the legal "The Chromium Authors" attributions.
"""

from _paths import SRC
import glob
import os
import re
import sys

NAME = "Slexion Browser"

PROTECT = ["Chromebook", "ChromeOS", "Chrome OS", "Chrome OS Flex"]

GRD_FILES = [
    os.path.join(SRC, "chrome/app/chromium_strings.grd"),
    os.path.join(SRC, "chrome/app/generated_resources.grd"),
    os.path.join(SRC, "chrome/app/settings_strings.grdp"),
    os.path.join(SRC, "chrome/app/settings_chromium_strings.grdp"),
]

def clean(text):
    text = text.replace("Google Chrome for Testing", NAME)
    text = text.replace("Google Chrome", NAME)
    text = text.replace("Google", NAME)
    # guard against accidental doubling
    while NAME + " " + NAME in text:
        text = text.replace(NAME + " " + NAME, NAME)
    return text

def de_brand(text):
    """Replace brand words in one text segment."""
    stash = {}
    for i, p in enumerate(PROTECT):
        key = "\x00%d\x00" % i
        while p in text:
            text = text.replace(p, key, 1)
            stash[key] = p
    text = clean(text)
    text = re.sub(r"\bChrome\b", NAME, text)
    for key, p in stash.items():
        text = text.replace(key, p)
    return text

def process(path, apply):
    raw = open(path, encoding="utf-8").read()
    # keep XML comments byte-identical (copyright headers live there)
    comments = []

    def keep_comment(m):
        comments.append(m.group(0))
        return "\x01%d\x01" % (len(comments) - 1)

    body = re.sub(r"<!--.*?-->", keep_comment, raw, flags=re.S)
    parts = re.split(r"(<[^>]*>)", body)
    total = 0
    for i, part in enumerate(parts):
        if part.startswith("<"):
            continue
        new = de_brand(part)
        if new != part:
            total += sum(1 for _ in re.finditer("Google|Chrome", part)) - \
                     sum(1 for _ in re.finditer("Google|Chrome", new))
            parts[i] = new
    out = "".join(parts)
    out = re.sub(r"\x01(\d+)\x01", lambda m: comments[int(m.group(1))], out)
    if apply and total:
        open(path, "w", encoding="utf-8", newline="").write(out)
    return total

FAMILIES = {
    "chrome": (GRD_FILES + sorted(glob.glob(os.path.join(SRC, "chrome/app/*.grdp"))),
               [os.path.join(SRC, "chrome/app/resources/*.xtb")]),
    "components": (sorted(glob.glob(os.path.join(SRC, "components/*.grd"))) +
                   sorted(glob.glob(os.path.join(SRC, "components/*.grdp"))) +
                   sorted(glob.glob(os.path.join(SRC, "components/*/strings/*.grdp"))),
                   [os.path.join(SRC, "components/strings/*.xtb")]),
    "ui": (sorted(glob.glob(os.path.join(SRC, "ui/strings/*.grd"))),
           [os.path.join(SRC, "ui/strings/translations/*.xtb")]),
    "omnibox": ([os.path.join(SRC, "components/omnibox/resources/"
                              "omnibox_pedal_synonyms.grd")],
                [os.path.join(SRC, "components/omnibox/resources/"
                              "translations/*.xtb")]),
}

def main():
    apply = "--apply" in sys.argv
    fam = next((a for a in sys.argv[1:] if a in FAMILIES), "chrome")
    grds, patterns = FAMILIES[fam]
    files = list(grds)
    for pat in patterns:
        files += sorted(glob.glob(pat))
    grand = 0
    touched = 0
    for f in files:
        n = process(f, apply)
        grand += n
        if n:
            touched += 1
    print(f"{'APPLIED' if apply else 'DRY-RUN'}: {grand} brand words in "
          f"{touched} files")

if __name__ == "__main__":
    main()
