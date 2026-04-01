from __future__ import annotations

import unittest

from ha_recorder.vlq import decode_uint_from, encode_uint


class VlqTests(unittest.TestCase):
    def test_round_trip(self) -> None:
        for value in [0, 1, 2, 127, 128, 255, 16384, 10**9]:
            encoded = encode_uint(value)
            decoded, offset = decode_uint_from(encoded)
            self.assertEqual(value, decoded)
            self.assertEqual(len(encoded), offset)

    def test_negative_rejected(self) -> None:
        with self.assertRaises(ValueError):
            encode_uint(-1)


if __name__ == "__main__":
    unittest.main()
