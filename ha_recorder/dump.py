from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from .config import load_config
from .history import read_day_file
from .state_codec import decode_state
from .util import escaped_entity_id


def run_dump(
    config_path: Path,
    entity_id: str,
    date_text: str | None,
) -> str:
    config = load_config(config_path)
    tz = ZoneInfo(config.timezone)
    date_range = parse_date_range(date_text, datetime.now(tz).date())
    day_files = list_day_files(config.data_dir, entity_id, date_range.start, date_range.end)
    if not day_files:
        raise FileNotFoundError(f"No local history files found for {entity_id} in range {date_range.label}")

    filtered_events = []
    kind: str | None = None
    for path in day_files:
        header, events = read_day_file(path)
        if kind is None:
            kind = header.kind
        elif kind != header.kind:
            raise ValueError(f"History kind mismatch for {entity_id}: {kind} vs {header.kind}")
        filtered_events.extend(events)

    assert kind is not None
    lines = [
        f"entity_id={entity_id} date={date_range.label} kind={kind} files={len(day_files)} events={len(filtered_events)}"
    ]
    for event in filtered_events:
        local_timestamp = event.timestamp.astimezone(tz).isoformat()
        decoded_value = decode_state(kind, event.encoded_value)
        lines.append(f"{local_timestamp}\t{event.encoded_value}\t{decoded_value}")
    return "\n".join(lines)


class DateRange:
    def __init__(self, start: date | None, end: date | None, label: str):
        self.start = start
        self.end = end
        self.label = label


def parse_date_range(value: str | None, default_day: date) -> DateRange:
    if value is None:
        return DateRange(default_day, default_day, default_day.isoformat())

    text = value.strip()
    if text.startswith("before "):
        end = date.fromisoformat(text.removeprefix("before ").strip()) - timedelta(days=1)
        return DateRange(None, end, text)

    if text.startswith("after "):
        start = date.fromisoformat(text.removeprefix("after ").strip()) + timedelta(days=1)
        return DateRange(start, None, text)

    if " to " in text:
        start_text, end_text = text.split(" to ", maxsplit=1)
        start = date.fromisoformat(start_text.strip())
        end = date.fromisoformat(end_text.strip())
        if start > end:
            raise ValueError("Date range start must be earlier than or equal to end")
        return DateRange(start, end, text)

    exact_day = date.fromisoformat(text)
    return DateRange(exact_day, exact_day, text)


def list_day_files(data_dir: Path, entity_id: str, start: date | None, end: date | None) -> list[Path]:
    sensor_root = data_dir / escaped_entity_id(entity_id)
    if not sensor_root.exists():
        return []

    matched: list[tuple[date, Path]] = []
    for path in sensor_root.glob("*/*"):
        if not path.is_file():
            continue
        local_day = _path_to_date(path)
        if start is not None and local_day < start:
            continue
        if end is not None and local_day > end:
            continue
        matched.append((local_day, path))

    matched.sort(key=lambda item: (item[0], item[1]))
    return [path for _, path in matched]


def _path_to_date(path: Path) -> date:
    year = int(path.parent.name)
    month_text, day_text = path.name.split("-", maxsplit=1)
    return date(year, int(month_text), int(day_text))
