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
        args = parser.parse_args(["dump", "binary_sensor.door", "--date", "2026-03-31 to 2026-04-01"])
        self.assertEqual("binary_sensor.door", args.entity_id)
        self.assertEqual("2026-03-31 to 2026-04-01", args.date)


if __name__ == "__main__":
    unittest.main()
