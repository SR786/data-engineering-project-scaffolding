import os

import requests

from ingestion.common.base_client import BaseClient


class ShopifyClient(BaseClient):
    SOURCE_NAME = "shopify"

    def __init__(self) -> None:
        super().__init__(
            base_url=os.environ["SHOPIFY_STORE_URL"],
            timeout=30,
            rate_limit_per_second=float(os.getenv("SHOPIFY_API_RATE_LIMIT_PER_SECOND", "2")),
        )

    def _build_session(self) -> requests.Session:
        session = requests.Session()
        session.headers.update({
            "X-Shopify-Access-Token": os.environ["SHOPIFY_ACCESS_TOKEN"],
            "Content-Type": "application/json",
        })
        session.mount("https://", self._make_retry_adapter())
        return session

    def _api_path(self, resource: str) -> str:
        version = os.getenv("SHOPIFY_API_VERSION", "2024-01")
        return f"/admin/api/{version}/{resource}"

    def get_orders(self, params: dict | None = None) -> dict:
        return self.get(self._api_path("orders.json"), params=params)

    def get_products(self, params: dict | None = None) -> dict:
        return self.get(self._api_path("products.json"), params=params)

    def get_customers(self, params: dict | None = None) -> dict:
        return self.get(self._api_path("customers.json"), params=params)

    def get_inventory_levels(self, params: dict | None = None) -> dict:
        return self.get(self._api_path("inventory_levels.json"), params=params)
