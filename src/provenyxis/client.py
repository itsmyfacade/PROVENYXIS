from __future__ import annotations

import time
from dataclasses import dataclass

import httpx


@dataclass
class ProvenyxisClient:
    base_url: str
    api_key: str | None = None
    timeout: float = 5.0
    retries: int = 2

    def retrieve(self, query: str, top_k: int = 5, department: str | None = None):
        headers = {"X-Provenyxis-API-Key": self.api_key} if self.api_key else {}
        payload = {"query": query, "top_k": top_k, "mode": "hybrid"}
        if department:
            payload["department"] = department
        last_error = None
        for attempt in range(self.retries + 1):
            try:
                response = httpx.post(
                    f"{self.base_url.rstrip('/')}/v1/retrieve",
                    json=payload,
                    headers=headers,
                    timeout=self.timeout,
                )
                response.raise_for_status()
                return response.json()
            except (httpx.HTTPError, ValueError) as exc:
                last_error = exc
                if attempt < self.retries:
                    time.sleep(0.1 * (attempt + 1))
        raise RuntimeError(
            f"PROVENYXIS retrieval failed after retries: {last_error}"
        ) from last_error
