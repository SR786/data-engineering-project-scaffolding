import os

import requests

from ingestion.common.base_client import BaseClient


class EcomExpressClient(BaseClient):
    SOURCE_NAME = "ecom_express"

    def __init__(self) -> None:
        super().__init__(
            base_url=os.environ["ECOMEXPRESS_BASE_URL"],
            timeout=int(os.getenv("ECOMEXPRESS_TIMEOUT_SECONDS", "30")),
        )

    def _build_session(self) -> requests.Session:
        session = requests.Session()
        # EcomExpress uses HTTP Basic Auth
        session.auth = (
            os.environ["ECOMEXPRESS_USERNAME"],
            os.environ["ECOMEXPRESS_PASSWORD"],
        )
        session.headers.update({"Content-Type": "application/json"})
        session.mount("https://", self._make_retry_adapter())
        return session

    def get_shipments(self, params: dict | None = None) -> dict:
        return self.get("/apiv2/fetch_awb/", params=params)

    def get_manifests(self, params: dict | None = None) -> dict:
        return self.get("/apiv2/manifest/", params=params)

    def get_ndr(self, params: dict | None = None) -> dict:
        return self.get("/apiv2/ndr/", params=params)
