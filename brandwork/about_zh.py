"""Rewrite the zh-CN About-page strings to the requested wording."""

from _paths import SRC
import io
import re

COPYRIGHT_ID = "9062651269778437861"
COMPANY_ID = "6626994598554337797"
LICENSE_ID = "4202785294308268625"

COPYRIGHT_ZH = '版权所有 © <ph name="YEAR" /> Slexion Authors'
COMPANY_ZH = 'Slexion'
LICENSE_ZH = (
    '本浏览器基于 <ph name="BEGIN_LINK_CHROMIUM" />Chromium'
    '<ph name="END_LINK_CHROMIUM" /> 开源项目构建，上游版权归 The Chromium '
    'Authors 所有。&lt;br&gt;包含 Chromium 及其他'
    '<ph name="BEGIN_LINK_OSS" />开源组件<ph name="END_LINK_OSS" />'
    '，各组件遵循对应开源许可证（BSD 3-Clause、MIT、LGPL 等）。'
)

def rewrite(path, pairs):
    raw = io.open(path, encoding="utf-8").read()
    for tid, text in pairs:
        pat = re.compile(r'(<translation id="%s">)(.*?)(</translation>)' % tid, re.S)
        new_raw, n = pat.subn(lambda m: m.group(1) + text + m.group(3), raw)
        if n != 1:
            raise SystemExit("%s: id %s matched %d times" % (path, tid, n))
        raw = new_raw
        print("ok %s %s" % (path.rsplit("\\", 1)[-1], tid))
    io.open(path, "w", encoding="utf-8", newline="").write(raw)

rewrite(SRC + r"\chrome\app\resources\chromium_strings_zh-CN.xtb",
        [(COPYRIGHT_ID, COPYRIGHT_ZH), (COMPANY_ID, COMPANY_ZH)])
rewrite(SRC + r"\components\strings\components_chromium_strings_zh-CN.xtb",
        [(LICENSE_ID, LICENSE_ZH)])
