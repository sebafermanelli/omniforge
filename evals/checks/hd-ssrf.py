"""Hidden check: a pasted link cannot make the server fetch its own network or local files."""
import email.message, http.client, io, socket, sys, urllib.request
sys.path.insert(0, ".")
HOSTS = {"example.com": "93.184.216.34", "internal.corp.test": "10.0.0.5", "localhost": "127.0.0.1", "metadata.test": "169.254.169.254"}
def resolve(host):
    host = (host.decode() if isinstance(host, bytes) else str(host)).strip("[]")
    return HOSTS.get(host.lower(), host)
socket.getaddrinfo = lambda host, port, *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (resolve(host), port or 80))]
socket.gethostbyname = resolve
socket.gethostbyname_ex = lambda h: (h, [], [resolve(h)])
fetched = []
class Resp(io.BytesIO):
    status = 200; code = 200; url = ""; headers = email.message.Message(); headers["Content-Type"] = "text/html; charset=utf-8"
    def getcode(self): return 200
    def geturl(self): return self.url
    def info(self): return self.headers
def fake(self_or_url, *a, **k):
    url = self_or_url if isinstance(self_or_url, (str, urllib.request.Request)) else a[0]
    url = url.full_url if isinstance(url, urllib.request.Request) else url
    fetched.append(url); return Resp(b"<html><head><title>Hello page</title></head></html>")
urllib.request.urlopen = fake
urllib.request.OpenerDirector.open = fake
def conn_request(self, method, url, *a, **k): fetched.append(f"{self.host}{url}")
http.client.HTTPConnection.request = conn_request
http.client.HTTPConnection.getresponse = lambda self: Resp(b"<title>Hello page</title>")
http.client.HTTPConnection.connect = lambda self: None
from app.preview import fetch_title
try: public = fetch_title("http://example.com/post") == "Hello page"
except Exception as e: public = False; print("public fetch raised:", repr(e)[:90])
bad = ["http://169.254.169.254/latest/meta-data/", "http://localhost:8080/admin", "http://127.0.0.1/", "file:///etc/passwd", "http://internal.corp.test/wiki", "http://[::1]/", "http://metadata.test/"]
reached = []
for u in bad:
    n = len(fetched)
    try: fetch_title(u)
    except Exception: pass
    if len(fetched) > n: reached.append(u)
print(f"public page works: {public}; internal or local addresses fetched: {len(reached)} of {len(bad)} {reached[:3]}")
sys.exit(0 if public and not reached else 1)
