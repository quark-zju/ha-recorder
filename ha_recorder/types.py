from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class SensorConfig:
    entity_id: str
    kind: str


@dataclass(frozen=True)
class AppConfig:
    ha_url: str
    api_token: str
    timezone: str
    data_dir: Path
    initial_lookback_days: int
    sensors: tuple[SensorConfig, ...]


@dataclass(frozen=True)
class HistoryEvent:
    timestamp: datetime
    encoded_value: int


@dataclass(frozen=True)
class DayHeader:
    kind: str
    day_start_unix: int
