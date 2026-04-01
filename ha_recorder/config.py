from __future__ import annotations

import tomllib
from pathlib import Path

from .types import AppConfig, SensorConfig


VALID_KINDS = {"bool", "uint"}


def load_config(path: Path) -> AppConfig:
    with path.open("rb") as handle:
        raw = tomllib.load(handle)

    sensors_raw = raw.get("sensors")
    if not isinstance(sensors_raw, list) or not sensors_raw:
        raise ValueError("Config must define at least one [[sensors]] entry")

    sensors: list[SensorConfig] = []
    for index, item in enumerate(sensors_raw, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"sensors[{index}] must be a table")
        entity_id = _require_str(item, "entity_id", f"sensors[{index}]")
        kind = _require_str(item, "kind", f"sensors[{index}]")
        if kind not in VALID_KINDS:
            raise ValueError(f"Unsupported sensor kind for {entity_id}: {kind}")
        sensors.append(SensorConfig(entity_id=entity_id, kind=kind))

    data_dir = Path(_require_str(raw, "data_dir", "root"))
    if not data_dir.is_absolute():
        data_dir = (path.parent / data_dir).resolve()

    initial_lookback_days = raw.get("initial_lookback_days", 7)
    if not isinstance(initial_lookback_days, int) or initial_lookback_days < 0:
        raise ValueError("initial_lookback_days must be a non-negative integer")

    return AppConfig(
        ha_url=_require_str(raw, "ha_url", "root").rstrip("/"),
        api_token=_require_str(raw, "api_token", "root"),
        timezone=_require_str(raw, "timezone", "root"),
        data_dir=data_dir,
        initial_lookback_days=initial_lookback_days,
        sensors=tuple(sensors),
    )


def _require_str(mapping: dict, key: str, context: str) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"Missing or invalid {key} in {context}")
    return value
