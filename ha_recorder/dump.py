from __future__ import annotations

from datetime import date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

from .config import load_config
from .history import read_day_file
from .state_codec import decode_state
from .util import data_file_path


def run_dump(
    config_path: Path,
    entity_id: str,
    day_text: str | None,
    from_text: str | None,
    to_text: str | None,
) -> str:
    config = load_config(config_path)
    tz = ZoneInfo(config.timezone)
    target_day = date.fromisoformat(day_text) if day_text else datetime.now(tz).date()
    day_marker = datetime.combine(target_day, time.min, tzinfo=tz)
    path = data_file_path(config.data_dir, entity_id, day_marker, tz)
    range_start = _parse_local_time_filter(target_day, tz, from_text)
    range_end = _parse_local_time_filter(target_day, tz, to_text)
    if range_start is not None and range_end is not None and range_start > range_end:
        raise ValueError("--from must be earlier than or equal to --to")

    header, events = read_day_file(path)
    filtered_events = [
        event
        for event in events
        if (range_start is None or event.timestamp >= range_start)
        and (range_end is None or event.timestamp <= range_end)
    ]
    lines = [
        f"entity_id={entity_id} date={target_day.isoformat()} kind={header.kind} events={len(filtered_events)} path={path}"
    ]
    for event in filtered_events:
        local_timestamp = event.timestamp.astimezone(tz).isoformat()
        decoded_value = decode_state(header.kind, event.encoded_value)
        lines.append(f"{local_timestamp}\t{event.encoded_value}\t{decoded_value}")
    return "\n".join(lines)


def _parse_local_time_filter(target_day: date, tz: ZoneInfo, value: str | None) -> datetime | None:
    if value is None:
        return None
    parsed_time = time.fromisoformat(value)
    return datetime.combine(target_day, parsed_time, tzinfo=tz).astimezone(ZoneInfo("UTC"))
