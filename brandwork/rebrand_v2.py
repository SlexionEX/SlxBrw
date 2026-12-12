"""Rebrand Chromium -> Slexion Browser across settings strings + all .xtb
translation files, while protecting legal attribution and ChromiumOS.

Run from the Chromium src root. Prints a per-file change count.
"""

from _paths import SRC
import glob
import os
import re
import sys

NAME = "Slexion Browser"

# Phrases that MUST keep "Chromium" (legal attribution / separate products).
PROTECT_PATTERNS = [
    r"The Chromium Authors",
    r"Chromium Authors",
    r"ChromiumOS",
    r"Chromium OS",
    r"Chromium \u64cd\u4f5c\u7cfb\u7edf",   # Chromium 操作系统
    r"Chromium (\u5f00\u6e90|\u9879\u76ee|\u793e\u533a|\u4ee3\u7801)",  # 开源/项目/社区/代码
    r"chromium\.org",
    r"chromium-review",
    r"Chromium \u5f00\u53d1\u8005",  # 开发者
    r"Chromium \u8ba1\u5212",        # 计划
]

def protect_mask(text):
    mask = bytearray(len(text))
    for pat in PROTECT_PATTERNS:
        for m in re.finditer(pat, text):
            for i in range(m.start(), m.end()):
                mask[i] = 1
    return mask

def replace_text(text):
    """Replace product-name Chromium occurrences, honouring the mask."""
    mask = protect_mask(text)
    out = []
    i = 0
    n = 0
    while True:
        j = text.find("Chromium", i)
        if j < 0:
            out.append(text[i:])
            break
        out.append(text[i:j])
        if mask[j]:
            out.append("Chromium")
        else:
            out.append(NAME)
            n += 1
        i = j + len("Chromium")
    return "".join(out), n

def process_xtb(path, apply):
    raw = open(path, encoding="utf-8").read()
    total = [0]

    def repl(m):
        new, n = replace_text(m.group(2))
        total[0] += n
        return m.group(1) + new + m.group(3)

    # Only <translation> bodies are touched; tags, comments and attributes
    # (which carry no user-visible text) stay byte-identical.
    out = re.sub(r"(<translation\b[^>]*>)(.*?)(</translation>)", repl, raw,
                 flags=re.S)
    if apply and total[0]:
        open(path, "w", encoding="utf-8", newline="").write(out)
    return total[0]

def process_grd(path, apply):
    raw = open(path, encoding="utf-8").read()
    # keep XML comments (copyright headers) verbatim
    parts = re.split(r"(<!--.*?-->)", raw, flags=re.S)
    total = 0
    out = []
    for k, part in enumerate(parts):
        if k % 2 == 1:
            out.append(part)
            continue
        new, n = replace_text(part)
        total += n
        out.append(new)
    if apply and total:
        open(path, "w", encoding="utf-8", newline="").write("".join(out))
    return total

def main():
    apply = "--apply" in sys.argv
    files = [os.path.join(SRC, "chrome/app/settings_chromium_strings.grdp"),
             os.path.join(SRC, "chrome/app/chromium_strings.grd")]
    files += sorted(glob.glob(os.path.join(SRC, "chrome/app/resources/chromium_strings_*.xtb")))
    files += sorted(glob.glob(os.path.join(SRC, "chrome/app/resources/generated_resources_*.xtb")))

    grand = 0
    touched = 0
    for f in files:
        n = process_xtb(f, apply) if f.endswith(".xtb") else process_grd(f, apply)
        grand += n
        if n:
            touched += 1
            if f.endswith("_zh-CN.xtb") or f.endswith(".grdp") or f.endswith(".grd"):
                print(f"{os.path.basename(f)}: {n}")
    print(f"{'APPLIED' if apply else 'DRY-RUN'}: {grand} replacements in {touched} files")

if __name__ == "__main__":
    main()
