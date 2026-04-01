from __future__ import annotations

import json
from datetime import datetime
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .types import SensorConfig
from .util import LOGGER


class HomeAssistantClient:
    def __init__(self, base_url: str, api_token: str):
        self._base_url = base_url.rstrip("/")
        self._api_token = api_token

    def fetch_history(self, sensor: SensorConfig, start: datetime, end: datetime) -> list[dict]:
        query = urlencode(
            {
                "filter_entity_id": sensor.entity_id,
                "minimal_response": "",
                "no_attributes": "",
                "end_time": end.isoformat(),
            }
        )
        url = f"{self._base_url}/api/history/period/{start.isoformat()}?{query}"
        request = Request(
            url,
            headers={
                "Authorization": f"Bearer {self._api_token}",
                "Content-Type": "application/json",
            },
        )

        with urlopen(request) as response:
            payload = json.load(response)

        if not payload:
            return []
        if not isinstance(payload, list) or not isinstance(payload[0], list):
            raise ValueError("Unexpected history response shape")
        LOGGER.debug("Fetched %s raw history rows for %s", len(payload[0]), sensor.entity_id)
        return payload[0]
