from __future__ import annotations


def encode_uint(value: int) -> bytes:
    if value < 0:
        raise ValueError("VLQ only supports non-negative integers")

    parts = bytearray()
    while True:
        chunk = value & 0x7F
        value >>= 7
        if value:
            parts.append(chunk | 0x80)
        else:
            parts.append(chunk)
            return bytes(parts)


def decode_uint_from(data: bytes, offset: int = 0) -> tuple[int, int]:
    value = 0
    shift = 0
    index = offset

    while True:
        if index >= len(data):
            raise ValueError("Unexpected end of VLQ stream")

        byte = data[index]
        value |= (byte & 0x7F) << shift
        index += 1

        if byte & 0x80 == 0:
            return value, index

        shift += 7
        if shift > 63:
            raise ValueError("VLQ value is too large")
