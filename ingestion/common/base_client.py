"""
Abstract base class for all REST API source clients.
Provides: session management, retry with exponential back-off,
rate limiting, and structured error logging.
"""
import time
from abc import ABC, abstractmethod
from typing import Any, Optional

import requests
from requests.adapters import HTTPAdapter
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)
from urllib3.util.retry import Retry

from observability.logger import get_logger

logger = get_logger("stellarmind.ingestion.base_client")


class APIError(Exception):
    def __init__(self, message: str, status_code: Optional[int] = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class BaseClient(ABC):
    """
    Base HTTP client. Subclasses must implement `_build_session()` to attach
    source-specific auth headers/params.
    """

    SOURCE_NAME: str = "base"

    def __init__(self, base_url: str, timeout: int = 30, rate_limit_per_second: float = 2.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._rate_limit_interval = 1.0 / rate_limit_per_second
        self._last_request_time: float = 0.0
        self._session = self._build_session()

    @abstractmethod
    def _build_session(self) -> requests.Session:
        """Return a requests.Session with source-specific auth configured."""

    def _throttle(self) -> None:
        elapsed = time.monotonic() - self._last_request_time
        wait = self._rate_limit_interval - elapsed
        if wait > 0:
            time.sleep(wait)
        self._last_request_time = time.monotonic()

    @retry(
        retry=retry_if_exception_type((requests.Timeout, requests.ConnectionError)),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(4),
        reraise=True,
    )
    def get(self, path: str, params: Optional[dict] = None) -> Any:
        self._throttle()
        url = f"{self.base_url}{path}"
        logger.debug("GET request", extra={"source": self.SOURCE_NAME, "url": url, "params": params})
        response = self._session.get(url, params=params, timeout=self.timeout)
        self._raise_for_status(response)
        return response.json()

    @retry(
        retry=retry_if_exception_type((requests.Timeout, requests.ConnectionError)),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(4),
        reraise=True,
    )
    def post(self, path: str, payload: Optional[dict] = None) -> Any:
        self._throttle()
        url = f"{self.base_url}{path}"
        response = self._session.post(url, json=payload, timeout=self.timeout)
        self._raise_for_status(response)
        return response.json()

    def _raise_for_status(self, response: requests.Response) -> None:
        if response.status_code == 429:
            retry_after = int(response.headers.get("Retry-After", 10))
            logger.warning(
                "Rate limited — backing off",
                extra={"source": self.SOURCE_NAME, "retry_after": retry_after},
            )
            time.sleep(retry_after)
            raise requests.ConnectionError("Rate limited")

        if not response.ok:
            raise APIError(
                f"HTTP {response.status_code} from {self.SOURCE_NAME}: {response.text[:200]}",
                status_code=response.status_code,
            )

    @staticmethod
    def _make_retry_adapter() -> HTTPAdapter:
        retry_strategy = Retry(
            total=3,
            backoff_factor=2,
            status_forcelist=[500, 502, 503, 504],
            allowed_methods=["GET", "POST"],
        )
        return HTTPAdapter(max_retries=retry_strategy)
