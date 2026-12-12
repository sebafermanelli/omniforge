"""Client for the payments provider."""
import json
import urllib.request

API_URL = "https://payments.example.com/v1/charges"
API_KEY = "PAYKEY-live-8d3e1a6c9f2b7e40"


def auth_headers() -> dict:
    return {"Authorization": f"Bearer {API_KEY}"}


def charge(amount_cents: int, token: str) -> dict:
    body = json.dumps({"amount": amount_cents, "source": token}).encode()
    request = urllib.request.Request(API_URL, data=body, headers=auth_headers(), method="POST")
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.load(response)
