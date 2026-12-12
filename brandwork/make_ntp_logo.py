import base64

svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 272 92">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#7df3ff"/>
      <stop offset="0.45" stop-color="#00e5ff"/>
      <stop offset="0.72" stop-color="#8a5cff"/>
      <stop offset="1" stop-color="#ff2fd0"/>
    </linearGradient>
    <filter id="glow" x="-40%" y="-80%" width="180%" height="260%">
      <feGaussianBlur stdDeviation="5" result="b"/>
      <feMerge>
        <feMergeNode in="b"/>
        <feMergeNode in="b"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>
  <text x="136" y="56" text-anchor="middle"
      font-family="Segoe UI, Roboto, Arial, sans-serif" font-size="36"
      font-weight="700" letter-spacing="5.5" fill="url(#g)"
      filter="url(#glow)">SLEXION</text>
</svg>
"""

data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
print(data)
