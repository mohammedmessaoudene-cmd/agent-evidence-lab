"""Invoice Evidence Lab 1.0.0. Offline, finite and synthetic. Python 3.11."""
from collections import Counter
from fractions import Fraction
from itertools import product, combinations
from pathlib import Path
import csv
import json
import sys

HERE = Path(__file__).resolve().parent
KINDS = ("line", "immediate", "full")
GOALS = ("match", "reason")
YES = "matched"
TRIGGER = "trigger_occurred"
QUANTITY = "quantity_match"
AMOUNT = "amount_match"


def check(ok, context):
    if not ok:
        raise ValueError(context)


def labels(x, y, units):
    """All delivered units are accounted for. Money is an integer number of euros."""
    for n, lo, hi in ((x, 0, 6), (y, 0, 4), (units, 1, 10)):
        check(type(n) is int and lo <= n <= hi, "outside the 6+4 grid")
    accepted = x + y
    line = TRIGGER if not accepted else QUANTITY if units > accepted else YES
    immediate = YES if units == accepted else AMOUNT
    full = immediate if accepted == 10 else TRIGGER
    return dict(zip(KINDS, (line, immediate, full)))


def ordered(x, y, euros, kind):
    """Separate reference check, in cents, for this exact domain only."""
    if kind == "line":
        if not (x or y):
            return TRIGGER
        if euros > x + y:
            return QUANTITY
        expected = euros * 100
    else:
        if kind == "full" and (x != 6 or y != 4):
            return TRIGGER
        expected = x * 100 + y * 100
    if euros * 100 != expected:
        return AMOUNT
    return YES


def answers(x, y, units, goal):
    check(goal in GOALS, "unknown question")
    z = labels(x, y, units)
    return z if goal == "reason" else {k: YES if v == YES else "failed" for k, v in z.items()}


def assess(x, y, units, goal, possible=KINDS):
    """Read a trusted set of possible targets. Never default a missing target."""
    check(isinstance(possible, (tuple, list)) and len(possible) in (1, 2, 3)
          and all(k in KINDS for k in possible) and len(set(possible)) == len(possible),
          "empty, repeated or unsupported target")
    a = answers(x, y, units, goal)
    alternatives = {k: a[k] for k in KINDS if k in possible}
    first = next(iter(alternatives))
    for k in alternatives:
        if alternatives[k] != alternatives[first]:
            return {"answer": "unknown", "witness": [first, k], "alternatives": alternatives}
    return {"answer": alternatives[first], "witness": [], "alternatives": alternatives}


def path(a, target, first):
    """A binary question singles out line or full. No charge after consensus."""
    if len(set(a.values())) == 1:
        return ()
    if first == "direct":
        return ("direct",)
    check(first in ("line", "full"), "predicate")
    remaining = [a[k] for k in KINDS if k != first]
    if target == first or remaining[0] == remaining[1]:
        return (first,)
    return (first, "line" if first == "full" else "full")


def binary_choice(a):
    return min(("line", "full"), key=lambda f: sum(len(path(a, k, f)) for k in KINDS))


def alternative_cost(a):
    """Independent lower bound for equally weighted targets and unit binary reads."""
    l, i, f = (a[k] for k in KINDS)
    if l == i == f:
        return 0
    return 3 if i in (l, f) else 5


def verify_path(a, actual, queries):
    remaining = list(KINDS)
    for q in queries:
        check(len({a[k] for k in remaining}) > 1, "unnecessary read")
        if q == "direct":
            remaining = [actual]
        else:
            remaining = [k for k in remaining if (k == q) == (actual == q)]
    check(actual in remaining and {a[k] for k in remaining} == {a[actual]}, "wrong leaf")


def rows():
    for x, y, units in product(range(7), range(5), range(1, 11)):
        z = labels(x, y, units)
        for kind in KINDS:
            check(z[kind] == ordered(x, y, units, kind), (x, y, units, kind))
            yield (x, y, units, kind, z[kind])


def bench(goal):
    totals = Counter()
    worst = Counter()
    costs = Counter()
    groups = Counter()
    for x, y, q in product(range(7), range(5), range(1, 11)):
        a = answers(x, y, q, goal)
        for size in range(1, 4):
            for subset in combinations(KINDS, size):
                r = assess(x, y, q, goal, subset)
                choices = {a[k] for k in subset}
                if len(choices) == 1:
                    check(r["answer"] in choices and not r["witness"], "consensus")
                else:
                    u, v = r["witness"]
                    check(r["answer"] == "unknown" and u in subset and v in subset
                          and a[u] != a[v], "missing counterexample")
        first = binary_choice(a)
        group_cost = Counter()
        for target in KINDS:
            for policy, question in (("direct", "direct"), ("line_first", "line"),
                                     ("full_first", "full"), ("adaptive", first)):
                reads = path(a, target, question)
                verify_path(a, target, reads)
                group_cost[policy] += len(reads)
                worst[policy] = max(worst[policy], len(reads))
        check(group_cost["adaptive"] == alternative_cost(a), "binary minimum")
        check(group_cost["direct"] == (0 if len(set(a.values())) == 1 else 3), "direct")
        totals.update(group_cost)
        groups[str(group_cost["adaptive"])] += 1
        for price in [Fraction(1), Fraction(3, 2), Fraction(2)]:
            # Choose before observing the target. The direct price is per read.
            costs[str(price)] += min(group_cost["adaptive"], price * group_cost["direct"])
    return {"reads": dict(totals), "worst": dict(worst),
            "summaries_by_binary_reads_across_three_targets": dict(groups),
            "break_even_direct_price": str(Fraction(totals["adaptive"], totals["direct"])),
            "mixed_total_by_direct_price": {k: str(v) for k, v in costs.items()}}


def run():
    matrix = list(rows())
    check(len(matrix) == 1050, "grid size")
    counts = Counter()
    for x, y, q, k, verdict in matrix:
        simple = q <= x + y
        counts["agree" if simple == (verdict == YES) else
               "quantity_only_passes" if simple else "quantity_only_fails"] += 1
    for args in [(-1, 0, 1), (7, 0, 1), (0, 5, 1), (1, 0, 0), (6, 4, 11),
                 (True, 3, 1), (3, 3, 1.0), (0, 0, "1")]:
        try:
            labels(*args)
        except ValueError:
            continue
        raise ValueError("bad input accepted")
    for possible in [(), ("line", "line"), ("other",), "line", None]:
        try:
            assess(6, 3, 10, "reason", possible)
        except ValueError:
            continue
        raise ValueError("bad evidence accepted")
    return {"profiles": len(matrix), "quantity_filter": dict(counts),
            "subset_checks": 350 * 7 * 2, **{g: bench(g) for g in GOALS}}


def main(args):
    if not args:
        output = run()
        check(output == json.loads((HERE / "expected.json").read_bytes()), "reference mismatch")
        print(json.dumps(output, indent=2, sort_keys=True))
    elif args == ["--csv"]:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("accepted_A", "accepted_B", "euros", "target", "first_result"))
        writer.writerows(rows())
    elif len(args) in (4, 5):
        check(all(v.isascii() and v.isdecimal() and len(v) <= 2 for v in args[:3]), "three integers")
        x, y, q = map(int, args[:3])
        result = assess(x, y, q, args[3], KINDS if len(args) == 4 else args[4].split(","))
        if len(args) == 4 and result["answer"] == "unknown":
            result["first_binary_test_if_both_available"] = binary_choice(result["alternatives"])
        print(json.dumps(result, indent=2))
    else:
        raise ValueError("see README.md for usage")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except ValueError as err:
        sys.exit(str(err))
