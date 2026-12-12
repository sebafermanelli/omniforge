"""Exchange rates from the partner API."""


class ApiError(Exception):
    def __init__(self, status):
        super().__init__(f"API error {status}")
        self.status = status


def fetch_rates(client):
    return client.get("/rates")
