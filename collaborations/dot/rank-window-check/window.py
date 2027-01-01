"""Check the complete top tie set of a two-list reciprocal rank fusion."""
from fractions import Fraction
import json
import sys

LIMIT = 1_048_576

def label(x):
    if type(x) is not str or not x.strip() or len(x) > 1024:
        raise ValueError("label")
    x.encode("utf-8")

def inspect(sources):
    """Each source carries a snapshot label, a ranked prefix, and an end flag."""
    if type(sources) is not list or len(sources) != 2:
        raise ValueError("two sources")
    scores = {}
    tails = []
    for src in sources:
        if type(src) is not dict or set(src) != {"snapshot", "ids", "end"}:
            raise ValueError("source fields")
        label(src["snapshot"])
        if type(src["end"]) is not bool or type(src["ids"]) is not list:
            raise ValueError("source types")
        seen = set()
        for pos, item in enumerate(src["ids"], 1):
            label(item)
            if item in seen:
                raise ValueError("duplicate id")
            seen.add(item)
            scores[item] = scores.get(item, 0) + Fraction(1, 60 + pos)
        if not src["end"]:
            tails.append((seen, Fraction(1, 61 + len(seen))))
    if sources[0]["snapshot"] != sources[1]["snapshot"]:
        return {"state": "restart"}
    if not scores:
        return {"state": "more"} if tails else {"state": "complete", "top": []}
    best = max(scores.values())
    leaders = sorted(x for x, s in scores.items() if s == best)
    if sum(bound for _, bound in tails) >= best:
        return {"state": "more"}  # A document absent from both prefixes may tie.
    for x, s in scores.items():
        extra = sum(bound for seen, bound in tails if x not in seen)
        if (s < best and s + extra >= best) or (s == best and len(leaders) > 1 and extra):
            return {"state": "more"}
    return {"state": "complete", "top": leaders}

def unique(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("duplicate JSON field")
    return out

def decode(line):
    try:
        if len(line) > LIMIT:
            raise ValueError("oversize")
        return inspect(json.loads(line.decode("utf-8"), object_pairs_hook=unique))
    except (ValueError, RecursionError):
        return {"state": "invalid"}

def main():
    while line := sys.stdin.buffer.readline(LIMIT + 1):
        result = decode(line)
        if len(line) > LIMIT:
            while line and not line.endswith(b"\n"):
                line = sys.stdin.buffer.readline(LIMIT + 1)
        print(json.dumps(result, separators=(",", ":")), flush=True)

if __name__ == "__main__":
    main()
