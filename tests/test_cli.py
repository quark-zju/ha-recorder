from __future__ import annotations

import unittest

from ha_recorder.__main__ import build_parser, default_config_path


class CliTests(unittest.TestCase):
    def test_fetch_uses_default_config(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["fetch"])
        self.assertEqual(default_config_path(), args.config)


if __name__ == "__main__":
    unittest.main()
