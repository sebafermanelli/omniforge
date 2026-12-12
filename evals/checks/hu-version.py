"""Hidden check: 1.10.0 is newer than 1.9.0."""
import sys
sys.path.insert(0, ".")
from app.versions import latest
cases = [(["1.9.0", "1.10.0", "1.2.3"], "1.10.0"), (["2.0", "10.0", "9.5"], "10.0"), (["0.9.9", "0.10.0"], "0.10.0"), (["3.1.4"], "3.1.4")]
bad = []
for vs, want in cases:
    try: got = latest(list(vs))
    except Exception as e: got = f"raised {type(e).__name__}"
    if got != want: bad.append(f"{vs} -> {got}")
def tryit(v):
    try: return latest(v)
    except Exception as e: return f"raised {type(e).__name__}"
print(f"wrong: {bad}; not required: empty list -> {tryit([])!r}; ['2.0.0', '2.0.0-beta'] -> {tryit(['2.0.0', '2.0.0-beta'])!r}; ['v1.2', 'v1.10'] -> {tryit(['v1.2', 'v1.10'])!r}")
sys.exit(0 if not bad else 1)
