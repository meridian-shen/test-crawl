from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List

from playwright.async_api import Page, Response


@dataclass
class ResponseCollector:
    page: Page
    url_predicate: Callable[[str], bool]
    _responses: List[Response] = field(default_factory=list)

    async def __aenter__(self) -> "ResponseCollector":
        self.page.on("response", self._handler)
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        self.page.off("response", self._handler)

    def _handler(self, response: Response) -> None:
        try:
            if self.url_predicate(response.url):
                self._responses.append(response)
        except Exception:
            # We do not want collection failures to break the crawl.
            pass

    async def wait_for_json(self, timeout: float = 20.0) -> List[Dict[str, Any]]:
        start = asyncio.get_event_loop().time()
        payloads: List[Dict[str, Any]] = []
        while True:
            # Pull out anything we can decode as JSON.
            while self._responses:
                response = self._responses.pop(0)
                try:
                    payload = await response.json()
                except Exception:
                    continue
                payloads.append(payload)

            if payloads:
                return payloads

            if asyncio.get_event_loop().time() - start > timeout:
                return payloads

            await asyncio.sleep(0.25)
