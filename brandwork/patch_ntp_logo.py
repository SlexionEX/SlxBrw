from _paths import SRC
import base64
import io
import os
import re

svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 272 92">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#00e5ff"/>
      <stop offset="0.42" stop-color="#4aa8ff"/>
      <stop offset="0.74" stop-color="#a35cff"/>
      <stop offset="1" stop-color="#ff2fd0"/>
    </linearGradient>
    <filter id="glow" x="-30%" y="-70%" width="160%" height="260%">
      <feGaussianBlur stdDeviation="4"/>
    </filter>
  </defs>
  <g filter="url(#glow)" opacity="0.75">
    <text x="136" y="56" text-anchor="middle"
        font-family="Segoe UI, Roboto, Arial, sans-serif" font-size="36"
        font-weight="700" letter-spacing="5.5" fill="url(#g)">SLEXION</text>
  </g>
  <text x="136" y="56" text-anchor="middle"
      font-family="Segoe UI, Roboto, Arial, sans-serif" font-size="36"
      font-weight="700" letter-spacing="5.5" fill="url(#g)">SLEXION</text>
</svg>
"""

b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")

path = os.path.join(SRC, 'chrome', 'browser', 'resources',
                  'new_tab_page', 'logo.css')
src = io.open(path, encoding="utf-8").read()
pattern = re.compile(r"--ntp-logo-image: url\(data:image/svg\+xml;base64,[A-Za-z0-9+/=]+\);")
new, count = pattern.subn("--ntp-logo-image: url(data:image/svg+xml;base64,%s);" % b64, src)
assert count == 2, "expected 2 replacements, got %d" % count
io.open(path, "w", encoding="utf-8", newline="").write(new)
print("patched", count, "entries, b64 len", len(b64))
