from __future__ import annotations

from typing import Any, Dict, Optional
import httpx


class HttpClient:
    def __init__(self, timeout_seconds: float = 15.0):
        self._client = httpx.Client(timeout=timeout_seconds)

    def post_json(self, url: str, payload: Dict[str, Any], headers: Optional[Dict[str, str]] = None) -> httpx.Response:
        return self._client.post(url, json=payload, headers=headers)

    def close(self) -> None:
        self._client.close()


