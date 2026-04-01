from __future__ import annotations

import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from ha_recorder.dump import parse_date_range, run_dump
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
            events = [
                HistoryEvent(day_start + timedelta(seconds=5), 3),
                HistoryEvent(day_start + timedelta(hours=1), 2),
            ]
            write_day_file(path, "bool", day_start, events)

            output = run_dump(config_path, "binary_sensor.door", "2026-03-31")
            self.assertIn("entity_id=binary_sensor.door", output)
            self.assertIn("files=1", output)
            self.assertIn("\ton", output)

    def test_run_dump_filters_by_date_range(self) -> None:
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

            first_day_start = datetime(2026, 3, 30, 0, 0, tzinfo=ZoneInfo("Asia/Shanghai")).astimezone(ZoneInfo("UTC"))
            second_day_start = datetime(2026, 3, 31, 0, 0, tzinfo=ZoneInfo("Asia/Shanghai")).astimezone(ZoneInfo("UTC"))
            third_day_start = datetime(2026, 4, 1, 0, 0, tzinfo=ZoneInfo("Asia/Shanghai")).astimezone(ZoneInfo("UTC"))
            write_day_file(
                data_dir / "binary_sensor.door" / "2026" / "03-30",
                "bool",
                first_day_start,
                [HistoryEvent(first_day_start + timedelta(minutes=10), 3)],
            )
            write_day_file(
                data_dir / "binary_sensor.door" / "2026" / "03-31",
                "bool",
                second_day_start,
                [HistoryEvent(second_day_start + timedelta(minutes=40), 2)],
            )
            write_day_file(
                data_dir / "binary_sensor.door" / "2026" / "04-01",
                "bool",
                third_day_start,
                [HistoryEvent(third_day_start + timedelta(hours=2), 3)],
            )

            output = run_dump(config_path, "binary_sensor.door", "2026-03-30 to 2026-03-31")
            self.assertIn("files=2", output)
            self.assertIn("events=2", output)
            self.assertIn("\toff", output)
            self.assertIn("\ton", output)
            self.assertNotIn("2026-04-01T02:00:00+08:00", output)

    def test_parse_date_range_special_syntax(self) -> None:
        before_range = parse_date_range("before 2026-03-31", date(2026, 4, 1))
        self.assertIsNone(before_range.start)
        self.assertEqual(date(2026, 3, 30), before_range.end)

        after_range = parse_date_range("after 2026-03-31", date(2026, 4, 1))
        self.assertEqual(date(2026, 4, 1), after_range.start)
        self.assertIsNone(after_range.end)


if __name__ == "__main__":
    unittest.main()
