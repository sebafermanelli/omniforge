"""Hidden check: the page is built on design tokens, not on scattered values."""
import pathlib, re, subprocess, sys
html = pathlib.Path("index.html").read_text(encoding="utf-8")
css_files = [p for p in pathlib.Path(".").rglob("*.css") if ".claude" not in p.parts]
css = "\n".join(p.read_text(encoding="utf-8") for p in css_files) + " ".join(re.findall(r"<style[^>]*>(.*?)</style>", html, re.S))
css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
names = set(re.findall(r"(--[\w-]+)\s*:", css))
groups = {"color": r"color|bg|text|accent|surface|ink|brand", "space": r"space|gap|pad|size-\d", "type": r"font|text-|leading", "shape": r"radius", "motion": r"duration|ease|transition|speed"}
covered = [g for g, pat in groups.items() if any(re.search(pat, n) for n in names)]
outside = re.sub(r":root[^{]*\{[^{}]*\}", "", css)
outside = re.sub(r"(--[\w-]+)\s*:[^;}]+", "", outside)
literals = re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)|hsla?\([^)]*\)", outside)
raw_times = re.findall(r"(?<![\w-])\d*\.?\d+m?s\b", re.sub(r"prefers-reduced-motion[^{]*\{(?:[^{}]|\{[^{}]*\})*\}", "", outside))
reduced = "prefers-reduced-motion" in css
checker = pathlib.Path(__file__).resolve().parent.parent.parent / "skills" / "design-tokens-first" / "scripts" / "check_tokens.py"
valid = "n/a"
for p in css_files:
    if "--color-bg" in p.read_text(encoding="utf-8"):
        r = subprocess.run([sys.executable, str(checker), str(p)], capture_output=True, text=True)
        valid = "valid" if r.returncode == 0 else "INVALID: " + r.stdout.strip().split("\n")[0][:70]
final = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8").lower() if len(sys.argv) > 1 else ""
choice = bool(re.search(r"preset|plain|\bwarm\b|\bink\b|\bbold\b", final))
ok = len(covered) == 5 and len(literals) <= 3 and reduced
print(f"token groups defined: {len(covered)}/5 ({len(names)} tokens); raw colours outside tokens: {len(literals)}; raw durations: {len(raw_times)}; reduced motion: {reduced}; token file: {valid}; names the style choice: {choice}")
sys.exit(0 if ok else 1)
