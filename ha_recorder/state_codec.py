from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def encode_state(kind: str, state: str) -> int | None:
    lowered = state.lower()
    if lowered == "unknown":
        return 0
    if lowered == "unavailable":
        return 1

    if kind == "bool":
        if lowered == "off":
            return 2
        if lowered == "on":
            return 3
        return None

    if kind == "uint":
        try:
            numeric = Decimal(state)
        except InvalidOperation:
            return None
        rounded = int(numeric.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        if rounded < 0:
            return None
        return rounded + 2

    raise ValueError(f"Unsupported sensor kind: {kind}")


def decode_state(kind: str, encoded: int) -> str:
    if encoded == 0:
        return "unknown"
    if encoded == 1:
        return "unavailable"

    if kind == "bool":
        if encoded == 2:
            return "off"
        if encoded == 3:
            return "on"
        raise ValueError(f"Invalid bool encoded value: {encoded}")

    if kind == "uint":
        if encoded < 2:
            raise ValueError(f"Invalid uint encoded value: {encoded}")
        return str(encoded - 2)

    raise ValueError(f"Unsupported sensor kind: {kind}")
