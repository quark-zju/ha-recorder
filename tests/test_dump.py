from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from ha_recorder.dump import run_dump
from ha_recorder.history import write_day_file
from ha_recorder.types import HistoryEvent


class DumpTests(unittest.TestCase):
    def test_run_dump_formats_local_values(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config_path = root / "config.toml"
            data_dir = root / "ha-data"
            config_path.write_text(
                '\n'.join(
                    [
                        'ha_url = "http://localhost:8123"',
                        'api_token = "token"',
                        'timezone = "Asia/Shanghai"',
                        f'data_dir = "{data_dir.name}"',
                        '',
                        '[[sensors]]',
                        'entity_id = "binary_sensor.door"',
                        'kind = "bool"',
                    ]
                ),
                encoding="utf-8",
            )

            day_start = datetime(2026, 3, 31, 0, 0, tzinfo=ZoneInfo("Asia/Shanghai")).astimezone(ZoneInfo("UTC"))
            path = data_dir / "binary_sensor.door" / "2026" / "03-31"
            events = [HistoryEvent(day_start + timedelta(seconds=5), 3)]
            write_day_file(path, "bool", day_start, events)

            output = run_dump(config_path, "binary_sensor.door", "2026-03-31")
            self.assertIn("entity_id=binary_sensor.door", output)
            self.assertIn("\ton", output)


if __name__ == "__main__":
    unittest.main()
