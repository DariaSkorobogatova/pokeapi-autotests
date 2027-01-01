"""Базовый HTTP-клиент: общая логика для API"""

import logging

import allure
import requests

logger = logging.getLogger(__name__)


class BaseClient:
    def __init__(self, base_url: str, timeout: int = 10):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()

    def get(self, path: str, **kwargs) -> requests.Response:
        url = f"{self.base_url}/{path.lstrip('/')}"
        return self._send(url, **kwargs)

    @allure.step("Перейти по ссылке {url}")
    def get_by_url(self, url: str) -> requests.Response:
        return self._send(url)

    def _send(self, url: str, **kwargs) -> requests.Response:
        logger.info("GET %s params=%s", url, kwargs.get("params"))
        response = self.session.get(url, timeout=self.timeout, **kwargs)
        logger.info(
            "-> %s %s (%.3f s)",
            response.status_code,
            response.url,
            response.elapsed.total_seconds(),
        )
        return response
