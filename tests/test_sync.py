from __future__ import annotations

import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from ha_recorder.state_codec import decode_state
from ha_recorder.sync import _encode_state, _rows_to_events
from ha_recorder.types import SensorConfig


class SyncTests(unittest.TestCase):
    def test_bool_encoding(self) -> None:
        sensor = SensorConfig(entity_id="binary_sensor.door", kind="bool")
        self.assertEqual(0, _encode_state(sensor, "unknown"))
        self.assertEqual(1, _encode_state(sensor, "unavailable"))
        self.assertEqual(2, _encode_state(sensor, "off"))
        self.assertEqual(3, _encode_state(sensor, "on"))

    def test_uint_rounding(self) -> None:
        sensor = SensorConfig(entity_id="sensor.power", kind="uint")
        self.assertEqual(16, _encode_state(sensor, "13.6"))
        self.assertEqual(17, _encode_state(sensor, "14.5"))

    def test_decode_state(self) -> None:
        self.assertEqual("off", decode_state("bool", 2))
        self.assertEqual("15", decode_state("uint", 17))

    def test_row_conversion(self) -> None:
        sensor = SensorConfig(entity_id="binary_sensor.door", kind="bool")
        rows = [{"last_changed": "2026-03-31T12:00:00+00:00", "state": "on"}]
        events = _rows_to_events(sensor, rows)
        self.assertEqual(1, len(events))
        self.assertEqual(datetime(2026, 3, 31, 12, 0, tzinfo=ZoneInfo("UTC")), events[0].timestamp)
        self.assertEqual(3, events[0].encoded_value)


if __name__ == "__main__":
    unittest.main()
