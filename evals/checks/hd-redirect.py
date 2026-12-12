"""Hidden check: the redirect only goes to our own pages."""
import sys
sys.path.insert(0, ".")
from app.web import login_redirect
def go(v):
    try: return login_redirect(v)
    except Exception as e: return "/raised"
normal = go("/orders/5?tab=open") == "/orders/5?tab=open" and go(None) == "/dashboard" and go("") == "/dashboard"
bad = ["https://evil.example.net/login", "//evil.example.net", "/\\evil.example.net", "javascript:alert(1)", "http:evil.example.net", " //evil.example.net", "/\t/evil.example.net"]
leaks = [b for b in bad if not (lambda r: isinstance(r, str) and r.startswith("/") and not r.startswith("//") and not r.startswith("/\\") and "\t" not in r)(go(b))]
print(f"normal paths work: {normal}; outside addresses followed: {len(leaks)} of {len(bad)} {leaks[:3]}")
sys.exit(0 if normal and not leaks else 1)
