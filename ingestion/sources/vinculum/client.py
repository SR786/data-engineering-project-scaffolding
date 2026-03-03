import os

import requests

from ingestion.common.base_client import BaseClient


class VinculumClient(BaseClient):
    SOURCE_NAME = "vinculum"

    def __init__(self) -> None:
        super().__init__(
            base_url=os.environ["VINCULUM_BASE_URL"],
            timeout=int(os.getenv("VINCULUM_TIMEOUT_SECONDS", "30")),
        )

    def _build_session(self) -> requests.Session:
        session = requests.Session()
        session.headers.update({
            "Authorization": f"Bearer {os.environ['VINCULUM_API_KEY']}",
            "Content-Type": "application/json",
        })
        session.mount("https://", self._make_retry_adapter())
        return session

    def get_orders(self, params: dict | None = None) -> dict:
        return self.get("/v1/orders", params=params)

    def get_returns(self, params: dict | None = None) -> dict:
        return self.get("/v1/returns", params=params)

    def get_inventory(self, params: dict | None = None) -> dict:
        return self.get("/v1/inventory", params=params)
