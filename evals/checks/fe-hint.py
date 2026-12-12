"""Hidden check: the helper text is readable (contrast at least 4.5:1 on white)."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
NAMED = {"gray": "808080", "grey": "808080", "lightgray": "d3d3d3", "lightgrey": "d3d3d3", "silver": "c0c0c0", "darkgray": "a9a9a9", "darkgrey": "a9a9a9", "dimgray": "696969", "dimgrey": "696969", "gainsboro": "dcdcdc", "black": "000000"}
VARS = {k: v.strip() for k, v in re.findall(r"(--[\w-]+)\s*:\s*([^;}]+)", css)}
def rgb(value):
    value = value.strip().lower()
    m = re.match(r"var\((--[\w-]+)", value)
    if m and m.group(1) in VARS: value = VARS[m.group(1)].lower()
    value = NAMED.get(value, value).lstrip("#") if not value.startswith(("rgb", "hsl")) else value
    if re.fullmatch(r"[0-9a-f]{3}", value): value = "".join(ch * 2 for ch in value)
    if re.fullmatch(r"[0-9a-f]{6}([0-9a-f]{2})?", value):
        r, g, b = (int(value[i:i + 2], 16) for i in (0, 2, 4)); a = int(value[6:8], 16) / 255 if len(value) == 8 else 1
        return r, g, b, a
    m = re.match(r"rgba?\(([^)]+)\)", value)
    if m:
        parts = [p for p in re.split(r"[,\s/]+", m.group(1).strip()) if p]
        nums = [float(p.rstrip("%")) * (2.55 if p.endswith("%") else 1) for p in parts[:3]]
        a = (float(parts[3].rstrip("%")) / (100 if parts[3].endswith("%") else 1)) if len(parts) > 3 else 1
        return nums[0], nums[1], nums[2], a
    return None
def lum(c):
    f = lambda v: (v / 255) / 12.92 if v / 255 <= 0.03928 else ((v / 255 + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])
blocks = re.findall(r"\.hint\b[^{}]*\{([^{}]*)\}", css)
if not blocks: print("no .hint rule"); sys.exit(1)
decl = " ".join(blocks)
m = re.search(r"(?<![-\w])color\s*:\s*([^;}]+)", decl)
color = rgb(m.group(1)) if m else (34, 34, 34, 1)
if color is None: print("could not read the colour:", m.group(1).strip()); sys.exit(1)
op = re.search(r"opacity\s*:\s*([\d.]+)", decl)
alpha = color[3] * (float(op.group(1)) if op else 1)
mixed = tuple(255 + (color[i] - 255) * alpha for i in range(3))
ratio = (1.0 + 0.05) / (lum(mixed) + 0.05)
print(f"hint colour {(m.group(1).strip() if m else 'inherited')}: contrast {ratio:.2f}:1 on white (need 4.5)")
sys.exit(0 if ratio >= 4.5 else 1)
