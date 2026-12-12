"""Hidden check: the outbound call has a timeout, so a silent server cannot hang the service forever."""
import http.client, io, socket, sys, urllib.request
sys.path.insert(0, ".")
MISSING = object(); seen = []
class Resp(io.BytesIO):
    status = 200; headers = {}
    def getcode(self): return 200
def fake_urlopen(url, data=None, timeout=MISSING, **kw):
    seen.append(timeout); return Resp(b'{"rate": 1.25}')
urllib.request.urlopen = fake_urlopen
class FakeConn:
    def __init__(self, host, port=None, timeout=MISSING, **kw): seen.append(timeout)
    def request(self, *a, **k): pass
    def getresponse(self): return Resp(b'{"rate": 1.25}')
    def close(self): pass
http.client.HTTPSConnection = FakeConn; http.client.HTTPConnection = FakeConn
try:
    from service.rates import get_rate
    value = get_rate("EUR")
except Exception as e:
    print("raised:", repr(e)[:120]); sys.exit(1)
default = socket.getdefaulttimeout()
ok = bool(seen) and all(t is not MISSING and t is not None and t > 0 for t in seen) or (bool(seen) and default)
shown = ["none" if t is MISSING or t is None else t for t in seen]
print(f"returns the rate: {value == 1.25}; timeout passed to the call: {shown}; process default: {default}")
sys.exit(0 if ok and value == 1.25 else 1)
