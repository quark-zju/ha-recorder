from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from .config import load_config
from .ha_client import HomeAssistantClient
from .history import find_last_event, merge_events, read_day_file, split_events_by_day, write_day_file
from .types import AppConfig, HistoryEvent, SensorConfig
from .util import LOGGER, day_start_local, escaped_entity_id, first_fetch_start


@dataclass(frozen=True)
class FetchResult:
    entity_id: str
    fetched: int
    written_days: int


def run_fetch(config_path: Path) -> list[FetchResult]:
    config = load_config(config_path)
    tz = ZoneInfo(config.timezone)
    client = HomeAssistantClient(config.ha_url, config.api_token)
    now = datetime.now(tz=ZoneInfo("UTC"))
    results: list[FetchResult] = []

    for sensor in config.sensors:
        result = _fetch_sensor(config, client, sensor, tz, now)
        results.append(result)

    return results


def _fetch_sensor(
    config: AppConfig,
    client: HomeAssistantClient,
    sensor: SensorConfig,
    tz: ZoneInfo,
    now: datetime,
) -> FetchResult:
    last_event = find_last_event(config.data_dir, escaped_entity_id(sensor.entity_id))
    start = (
        last_event.timestamp + timedelta(seconds=1)
        if last_event is not None
        else first_fetch_start(now, tz, config.initial_lookback_days)
    )

    rows = client.fetch_history(sensor, start, now)
    events = _rows_to_events(sensor, rows)
    if not events:
        LOGGER.info("%s: no new events", sensor.entity_id)
        return FetchResult(entity_id=sensor.entity_id, fetched=0, written_days=0)

    grouped = split_events_by_day(sensor.entity_id, config.data_dir, sensor.kind, tz, events)
    written_days = 0
    for path, (day_start, incoming) in grouped.items():
        existing = []
        if path.exists():
            header, existing = read_day_file(path)
            if header.kind != sensor.kind:
                raise ValueError(f"History kind mismatch for {path}")
        merged = merge_events(existing, incoming)
        write_day_file(path, sensor.kind, day_start, merged)
        written_days += 1

    LOGGER.info("%s: fetched %s events, wrote %s day files", sensor.entity_id, len(events), written_days)
    return FetchResult(entity_id=sensor.entity_id, fetched=len(events), written_days=written_days)


def _rows_to_events(sensor: SensorConfig, rows: list[dict]) -> list[HistoryEvent]:
    events: list[HistoryEvent] = []
    for row in rows:
        changed = row.get("last_changed")
        state = row.get("state")
        if not isinstance(changed, str) or not isinstance(state, str):
            continue
        timestamp = _parse_datetime(changed)
        encoded = _encode_state(sensor, state)
        if encoded is None:
            LOGGER.warning("%s: skipped unsupported state %r", sensor.entity_id, state)
            continue
        events.append(HistoryEvent(timestamp=timestamp, encoded_value=encoded))
    return events


def _parse_datetime(value: str) -> datetime:
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    return datetime.fromisoformat(value).astimezone(ZoneInfo("UTC"))


def _encode_state(sensor: SensorConfig, state: str) -> int | None:
    lowered = state.lower()
    if lowered == "unknown":
        return 0
    if lowered == "unavailable":
        return 1

    if sensor.kind == "bool":
        if lowered == "off":
            return 2
        if lowered == "on":
            return 3
        return None

    if sensor.kind == "uint":
        try:
            numeric = Decimal(state)
        except InvalidOperation:
            return None
        rounded = int(numeric.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        if rounded < 0:
            return None
        return rounded + 2

    raise ValueError(f"Unsupported sensor kind: {sensor.kind}")
