from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from .types import DayHeader, HistoryEvent
from .util import data_file_path, day_start_local
from .vlq import decode_uint_from, encode_uint


MAGIC = b"HAR"
KIND_TO_BYTE = {"bool": 1, "uint": 2}
BYTE_TO_KIND = {value: key for key, value in KIND_TO_BYTE.items()}


def encode_day(kind: str, day_start: datetime, events: Iterable[HistoryEvent]) -> bytes:
    if kind not in KIND_TO_BYTE:
        raise ValueError(f"Unsupported kind: {kind}")

    day_start_unix = int(day_start.timestamp())
    payload = bytearray(MAGIC)
    payload.append(KIND_TO_BYTE[kind])
    payload.extend(encode_uint(day_start_unix))

    previous = day_start
    for event in sorted(events, key=lambda item: item.timestamp):
        delta_seconds = int((event.timestamp - previous).total_seconds())
        if delta_seconds < 0:
            raise ValueError("Events must be sorted and not precede day start")
        payload.extend(encode_uint(delta_seconds))
        payload.extend(encode_uint(event.encoded_value))
        previous = event.timestamp

    return bytes(payload)


def decode_day(data: bytes) -> tuple[DayHeader, list[HistoryEvent]]:
    if len(data) < 4 or data[:3] != MAGIC:
        raise ValueError("Invalid history file magic")

    kind_byte = data[3]
    kind = BYTE_TO_KIND.get(kind_byte)
    if kind is None:
        raise ValueError(f"Unsupported history kind byte: {kind_byte}")

    offset = 4
    day_start_unix, offset = decode_uint_from(data, offset)
    day_start = datetime.fromtimestamp(day_start_unix, tz=ZoneInfo("UTC"))
    header = DayHeader(kind=kind, day_start_unix=day_start_unix)

    previous = day_start
    events: list[HistoryEvent] = []
    while offset < len(data):
        delta_seconds, offset = decode_uint_from(data, offset)
        encoded_value, offset = decode_uint_from(data, offset)
        event_time = previous + timedelta(seconds=delta_seconds)
        events.append(HistoryEvent(timestamp=event_time, encoded_value=encoded_value))
        previous = event_time

    return header, events


def read_day_file(path: Path) -> tuple[DayHeader, list[HistoryEvent]]:
    return decode_day(path.read_bytes())


def write_day_file(path: Path, kind: str, day_start: datetime, events: Iterable[HistoryEvent]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(path.suffix + ".tmp")
    temp_path.write_bytes(encode_day(kind, day_start, events))
    temp_path.replace(path)


def merge_events(existing: Iterable[HistoryEvent], incoming: Iterable[HistoryEvent]) -> list[HistoryEvent]:
    merged: dict[datetime, int] = {}
    for event in existing:
        merged[event.timestamp] = event.encoded_value
    for event in incoming:
        merged[event.timestamp] = event.encoded_value
    return [
        HistoryEvent(timestamp=timestamp, encoded_value=merged[timestamp])
        for timestamp in sorted(merged)
    ]


def split_events_by_day(
    entity_id: str,
    root: Path,
    kind: str,
    tz: ZoneInfo,
    events: Iterable[HistoryEvent],
) -> dict[Path, tuple[datetime, list[HistoryEvent]]]:
    buckets: dict[Path, tuple[datetime, list[HistoryEvent]]] = {}
    for event in events:
        path = data_file_path(root, entity_id, event.timestamp, tz)
        day_start = day_start_local(event.timestamp, tz).astimezone(ZoneInfo("UTC"))
        _, day_events = buckets.setdefault(path, (day_start, []))
        day_events.append(event)
    return buckets


def find_last_event(root: Path, entity_id: str) -> HistoryEvent | None:
    sensor_root = root / entity_id
    if not sensor_root.exists():
        return None

    day_files = sorted(path for path in sensor_root.glob("*/*") if path.is_file())
    if not day_files:
        return None

    _, events = read_day_file(day_files[-1])
    return events[-1] if events else None
