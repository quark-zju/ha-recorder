from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from ha_recorder.history import decode_day, encode_day, merge_events, read_day_file, split_events_by_day, write_day_file
from ha_recorder.types import HistoryEvent


class HistoryTests(unittest.TestCase):
    def test_day_round_trip(self) -> None:
        day_start = datetime(2026, 3, 31, 0, 0, tzinfo=ZoneInfo("UTC"))
        events = [
            HistoryEvent(day_start + timedelta(seconds=10), 2),
            HistoryEvent(day_start + timedelta(seconds=25), 3),
        ]
        payload = encode_day("bool", day_start, events)
        header, decoded = decode_day(payload)
        self.assertEqual("bool", header.kind)
        self.assertEqual(events, decoded)

    def test_merge_events_prefers_incoming(self) -> None:
        timestamp = datetime(2026, 3, 31, 0, 0, tzinfo=ZoneInfo("UTC"))
        merged = merge_events(
            [HistoryEvent(timestamp, 2)],
            [HistoryEvent(timestamp, 3)],
        )
        self.assertEqual([HistoryEvent(timestamp, 3)], merged)

    def test_split_events_by_day(self) -> None:
        tz = ZoneInfo("Asia/Shanghai")
        root = Path("/tmp/ha-data")
        events = [
            HistoryEvent(datetime(2026, 3, 31, 15, 0, tzinfo=ZoneInfo("UTC")), 2),
            HistoryEvent(datetime(2026, 3, 31, 16, 0, tzinfo=ZoneInfo("UTC")), 3),
        ]
        buckets = split_events_by_day("binary_sensor.door", root, "bool", tz, events)
        self.assertEqual(2, len(buckets))

    def test_write_and_read_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "day"
            day_start = datetime(2026, 3, 31, 0, 0, tzinfo=ZoneInfo("UTC"))
            events = [HistoryEvent(day_start + timedelta(seconds=5), 2)]
            write_day_file(path, "bool", day_start, events)
            header, decoded = read_day_file(path)
            self.assertEqual("bool", header.kind)
            self.assertEqual(events, decoded)


if __name__ == "__main__":
    unittest.main()
