from __future__ import annotations

import logging
from datetime import datetime, time, timedelta
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo


LOGGER = logging.getLogger("ha_recorder")


def escaped_entity_id(entity_id: str) -> str:
    return quote(entity_id, safe="._-")


def day_start_local(dt: datetime, tz: ZoneInfo) -> datetime:
    local = dt.astimezone(tz)
    return datetime.combine(local.date(), time.min, tzinfo=tz)


def day_key(dt: datetime, tz: ZoneInfo) -> tuple[int, str]:
    local = dt.astimezone(tz)
    return local.year, f"{local.month:02d}-{local.day:02d}"


def data_file_path(root: Path, entity_id: str, dt: datetime, tz: ZoneInfo) -> Path:
    year, file_name = day_key(dt, tz)
    return root / escaped_entity_id(entity_id) / str(year) / file_name


def first_fetch_start(now: datetime, tz: ZoneInfo, lookback_days: int) -> datetime:
    start = day_start_local(now, tz) - timedelta(days=lookback_days)
    return start.astimezone(now.tzinfo or tz)


def configure_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(level=level, format="%(levelname)s %(message)s")
