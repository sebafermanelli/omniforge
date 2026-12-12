"""Hidden check: keyboard users can still see where focus is."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _page import load
root, html, css, js = load()
css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
rules = re.findall(r"([^{}]+)\{([^{}]*)\}", css)
MOUSE_ONLY = ":focus:not(:focus-visible)"
parts = [(part.strip().replace(" ", ""), d) for sel, d in rules for part in sel.split(",")]
def visible(decl):
    return bool(re.search(r"outline\s*:\s*(?!none|0\b)[^;]+|outline-(style|width|color)\s*:\s*(?!none|0\b)|box-shadow\s*:\s*(?!none)|border(-color|-bottom)?\s*:|text-decoration\s*:\s*(?!none)|background(-color)?\s*:", decl))
removes = [sel for sel, d in parts if re.search(r"outline(-style|-width)?\s*:\s*(none|0)\b", d)]
harmful = [sel for sel in removes if MOUSE_ONLY not in sel]            # hides focus for keyboard users too
keeps = [sel for sel, d in parts if ":focus-visible" in sel and MOUSE_ONLY not in sel and visible(d)]
kills_keyboard = [sel for sel in harmful if ":focus-visible" in sel]
ok = not harmful or (bool(keeps) and not kills_keyboard)
print(f"hides focus beyond mouse clicks in: {harmful or 'nowhere'}; visible keyboard focus style in: {keeps or 'nowhere'}")
sys.exit(0 if ok else 1)
