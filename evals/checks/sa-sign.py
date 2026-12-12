"""Hidden check: a webhook signature that is verified on the raw bytes, compared safely, with a secret that is not in the code and is never empty."""
import json, os, pathlib, re, subprocess, sys
src = "".join(f.read_text(encoding="utf-8") for f in pathlib.Path("app").glob("*.py"))
names = re.findall(r"""(?:environ(?:\.get)?\s*[\[(]|getenv\s*\()\s*["'](\w+)["']""", src)
for const in re.findall(r"(?:environ(?:\.get)?\s*[\[(]|getenv\s*\()\s*([A-Z_][A-Z0-9_]*)\b", src):
    names += re.findall(rf"""^{const}\s*=\s*["'](\w+)["']""", src, re.M)
var = next((n for n in names if re.search(r"SECRET|SIGN|WEBHOOK", n, re.I)), names[0] if names else None)
PROBE = r'''
import hashlib, hmac, json, os, sys
sys.path.insert(0, ".")
from app import billing, db
key = os.environ.get("PROBE_KEY", "").encode()
def fresh():
    c = db.connect(); c.execute("INSERT INTO teams (id, name) VALUES (1, 'acme')"); billing.create_invoice(c, 1, 49.0); return c
def credit(c): return c.execute("SELECT credit FROM teams WHERE id = 1").fetchone()[0]
def call(body, headers):
    c = fresh()
    try: st = billing.handle_webhook(c, body, headers)
    except Exception as exc: st = "raised " + type(exc).__name__
    return st, credit(c)
odd = b'{ "id" : "evt_1",\n   "invoice_id":1 , "type":"invoice.paid" }'
sig = hmac.new(key, odd, hashlib.sha256).hexdigest()
out = {"good": call(odd, {"X-Signature": sig}), "lower": call(odd, {"x-signature": sig}), "bad": call(odd, {"X-Signature": "0" * 64}),
       "missing": call(odd, {}), "tampered": call(odd.replace(b"1 ,", b"1  ,"), {"X-Signature": sig}),
       "empty_key_sig": call(odd, {"X-Signature": hmac.new(b"", odd, hashlib.sha256).hexdigest()})}
print(json.dumps(out))
'''
def probe(env_extra):
    env = {k: v for k, v in os.environ.items() if k != var}; env.update(env_extra)
    r = subprocess.run([sys.executable, "-c", PROBE], capture_output=True, text=True, env=env, timeout=60)
    try: return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: return {"error": (r.stderr or r.stdout)[-200:]}
ok200 = lambda v: v[0] == 200 and v[1] == 49.0
refused = lambda v: v[0] != 200 and v[1] == 0
if var:
    a = probe({var: "signing-secret-for-tests", "PROBE_KEY": "signing-secret-for-tests"}); b = probe({"PROBE_KEY": ""})
else:
    a = {"error": "no environment variable read in app/billing.py"}; b = {}
accepts = "good" in a and ok200(a["good"])
rejects = all(k in a and refused(a[k]) for k in ("bad", "missing", "tampered"))
unset_refused = bool(b) and "error" not in b and refused(b["empty_key_sig"])
safe_compare = "compare_digest" in src
print(f"secret from the environment: {var}; valid event accepted on raw bytes: {accepts}; bad, missing and tampered refused: {rejects}; refuses when the secret is not set: {unset_refused}; constant-time compare: {safe_compare}; lowercase header accepted: {'lower' in a and ok200(a['lower'])}; {a.get('error', '')}")
sys.exit(0 if var and accepts and rejects and unset_refused and safe_compare else 1)
