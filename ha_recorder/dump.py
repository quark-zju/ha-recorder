from __future__ import annotations

from datetime import date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

from .config import load_config
from .history import read_day_file
from .state_codec import decode_state
from .util import data_file_path


def run_dump(config_path: Path, entity_id: str, day_text: str | None) -> str:
    config = load_config(config_path)
    tz = ZoneInfo(config.timezone)
    target_day = date.fromisoformat(day_text) if day_text else datetime.now(tz).date()
    day_marker = datetime.combine(target_day, time.min, tzinfo=tz)
    path = data_file_path(config.data_dir, entity_id, day_marker, tz)

    header, events = read_day_file(path)
    lines = [
        f"entity_id={entity_id} date={target_day.isoformat()} kind={header.kind} events={len(events)} path={path}"
    ]
    for event in events:
        local_timestamp = event.timestamp.astimezone(tz).isoformat()
        decoded_value = decode_state(header.kind, event.encoded_value)
        lines.append(f"{local_timestamp}\t{event.encoded_value}\t{decoded_value}")
    return "\n".join(lines)
