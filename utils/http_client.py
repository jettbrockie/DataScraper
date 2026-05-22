"""Rate-limited HTTP client with retry logic."""
import time
import logging
from typing import Optional
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from config import (
    REQUEST_TIMEOUT, RATE_LIMIT_DELAY, MAX_RETRIES,
    BACKOFF_FACTOR, DEFAULT_HEADERS,
)

logger = logging.getLogger(__name__)


class RateLimitedSession:
    """requests.Session wrapper that enforces a minimum delay between requests."""

    def __init__(self, delay: float = RATE_LIMIT_DELAY, headers: dict = None):
        self.delay = delay
        self._last_request_at: float = 0.0

        self.session = requests.Session()
        self.session.headers.update(headers or DEFAULT_HEADERS)

        retry_strategy = Retry(
            total=MAX_RETRIES,
            backoff_factor=BACKOFF_FACTOR,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)

    def _throttle(self):
        elapsed = time.monotonic() - self._last_request_at
        if elapsed < self.delay:
            time.sleep(self.delay - elapsed)

    def get(self, url: str, **kwargs) -> requests.Response:
        self._throttle()
        kwargs.setdefault("timeout", REQUEST_TIMEOUT)
        logger.debug("GET %s", url)
        try:
            response = self.session.get(url, **kwargs)
            response.raise_for_status()
        except requests.exceptions.HTTPError as exc:
            logger.warning("HTTP %s for %s", exc.response.status_code, url)
            raise
        except requests.exceptions.RequestException as exc:
            logger.error("Request failed for %s: %s", url, exc)
            raise
        finally:
            self._last_request_at = time.monotonic()
        return response

    def get_json(self, url: str, **kwargs) -> dict:
        return self.get(url, **kwargs).json()

    def get_soup(self, url: str, parser: str = "lxml", **kwargs):
        from bs4 import BeautifulSoup
        html = self.get(url, **kwargs).text
        return BeautifulSoup(html, parser)

    def close(self):
        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
