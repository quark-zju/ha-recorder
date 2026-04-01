from __future__ import annotations

import unittest

from ha_recorder.__main__ import build_parser, default_config_path


class CliTests(unittest.TestCase):
    def test_fetch_uses_default_config(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["fetch"])
        self.assertEqual(default_config_path(), args.config)

    def test_dump_arguments(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["dump", "binary_sensor.door", "--date", "2026-03-31", "--from", "00:10", "--to", "01:20"])
        self.assertEqual("binary_sensor.door", args.entity_id)
        self.assertEqual("2026-03-31", args.date)
        self.assertEqual("00:10", args.from_time)
        self.assertEqual("01:20", args.to_time)


if __name__ == "__main__":
    unittest.main()
