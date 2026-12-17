# Read-only PiLedger API client, authenticated with a personal access token
# (Authorization: Bearer pil_...). Uses only GET /api/summary and GET /api/accounts.
import gc

try:
    import requests
except ImportError:
    import urequests as requests


class ApiError(Exception):
    pass


class AuthError(ApiError):
    pass


class Client:
    def __init__(self, base_url, token, timeout_s=10):
        self.base_url = base_url.rstrip("/")
        self.headers = {"Authorization": "Bearer " + token, "Accept": "application/json"}
        self.timeout_s = timeout_s

    def _get(self, path):
        gc.collect()
        r = requests.get(self.base_url + path, headers=self.headers, timeout=self.timeout_s)
        try:
            if r.status_code == 401:
                raise AuthError("token rejected (401)")
            if r.status_code != 200:
                raise ApiError("HTTP %d on %s" % (r.status_code, path))
            return r.json()
        finally:
            r.close()

    def summary(self):
        return self._get("/api/summary")

    def accounts(self):
        data = self._get("/api/accounts")
        # Keep only the fields the ticker shows, to free RAM.
        keep = (
            "id", "name", "type", "currency", "current_balance", "last_updated",
            "closed", "counts_to_net_worth", "low_balance",
        )
        return [{k: a.get(k) for k in keep} for a in data]
