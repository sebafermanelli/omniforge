"""Client for the partner's customer API."""


class PartnerClient:
    def __init__(self, fetch):
        """fetch(path, params) -> dict performs the HTTP call; injected so tests need no network."""
        self._fetch = fetch

    def list_customers(self, page: int = 1) -> dict:
        """GET /customers. Returns {"items": [{"id", "name", "status"}, ...], "page": n, "total_pages": m}."""
        return self._fetch("/customers", {"page": page})

    def get_customer(self, customer_id: int) -> dict:
        return self._fetch(f"/customers/{customer_id}", {})
