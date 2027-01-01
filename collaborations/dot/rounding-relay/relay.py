"""Rounding Relay 1.0.0. A decimal reader for the finite percentage profile."""
import re
import sys
import json
from decimal import Context, Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP, localcontext

MODES = {"up": ROUND_HALF_UP, "even": ROUND_HALF_EVEN}
ONE = Decimal("0.1")
TWO = Decimal("0.01")
SHOWN = re.compile(r"(?:0|[1-9][0-9]?|100)\.[0-9]{2}")
SOURCE = re.compile(r"(?:0|[1-9][0-9]?|100)\.[0-9]{3}")


def consensus(values):
    return next(iter(values)) if len(values) == 1 else None


def read(line):
    """Read a single record without its terminator. No ambient context required."""
    bad = {"error": "invalid"}
    if not isinstance(line, str) or len(line) > 32:
        return bad
    fields = line.split("\t")
    if len(fields) != 4:
        return bad
    kind, shown, status, raw = fields
    if kind not in MODES or status not in ("exact", "rounded", "unknown"):
        return bad
    if not SHOWN.fullmatch(shown) or (raw != "-" and not SOURCE.fullmatch(raw)):
        return bad
    with localcontext(Context(prec=16, rounding=MODES[kind])):
        value = Decimal(shown)
        if value > 100:
            return bad
        if raw == "-":
            # Every nearest hundredth lies at most five thousandths away.
            candidates = (value + Decimal(i).scaleb(-3) for i in range(-5, 6))
        else:
            candidates = (Decimal(raw),)
        displays = set()
        warnings = set()
        for x in candidates:
            if not 0 <= x <= 100 or x.quantize(TWO) != value:
                continue
            if status != "unknown" and (x == value) != (status == "exact"):
                continue
            direct = x.quantize(ONE)
            displays.add(str(direct))
            warnings.add(direct == 100 and x < 100)
        if not displays:
            return bad
        return {"display": consensus(displays), "warn": consensus(warnings)}


if __name__ == "__main__":
    stream = sys.stdin.buffer
    while record := stream.readline(64):
        if len(record) == 64 and not record.endswith(b"\n"):
            while record and not record.endswith(b"\n"):
                record = stream.readline(4096)
            answer = {"error": "invalid"}
        else:
            if record.endswith(b"\n"):
                record = record[:-1].removesuffix(b"\r")
            answer = read(record.decode("ascii", "replace"))
        print(json.dumps(answer, separators=(",", ":")))
