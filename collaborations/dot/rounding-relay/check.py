"""Exhaustive forward oracle and two-process interoperability check. No network."""
import json
import subprocess
import sys
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
from pathlib import Path

HERE = Path(__file__).resolve().parent
READERS = {"python": [sys.executable, "-I", "-B", "-S", "-X", "utf8", "relay.py"],
           "node": ["node", "relay.mjs"]}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def compare(lines, answers, ending="\n"):
    payload = (ending.join(lines) + ending).encode("ascii")
    for name, cmd in READERS.items():
        out = subprocess.run(cmd, cwd=HERE, input=payload, capture_output=True,
                             timeout=60, check=True)
        received = out.stdout.decode("utf-8").splitlines()
        require(len(received) == len(answers), (name, "row count"))
        for s, expected, record in zip(received, answers, lines):
            actual = json.loads(s)
            require(json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True),
                    (name, record, actual, expected))


def unanimous(outcomes):
    # Compute each question separately. One answer can be certain without the other.
    d = {x for x, _ in outcomes}
    w = {x for _, x in outcomes}
    return {"display": d.pop() if len(d) == 1 else None,
            "warn": w.pop() if len(w) == 1 else None}


def grid(rule, mode):
    def rounding(value, scale):
        return value.quantize(scale, rounding=mode)

    one, two = Decimal("0.1"), Decimal("0.01")
    records = []
    answers = []
    known = defaultdict(list)
    missing = defaultdict(list)
    changes = passages = 0
    for i in range(100001):
        raw = Decimal(i).scaleb(-3)
        shown = rounding(raw, two)
        direct = rounding(raw, one)
        via = rounding(shown, one)
        changes += via != direct
        passages += via == 100 and direct < 100
        state = "exact" if raw == shown else "rounded"
        outcome = (str(direct), direct == 100 and raw < 100)
        known[str(shown), state].append(outcome)
        missing[str(shown), "unknown"].append(outcome)
        records.append(f"{rule}\t{shown}\t{state}\t{raw}")
        answers.append({"display": outcome[0], "warn": outcome[1]})
        if len(records) == 20000:
            compare(records, answers)
            records, answers = [], []
    report = {"sources": 100001, "double_rounding_changes": changes,
              "false_passages_to_100": passages}
    for label, groups in (("with_basis", known), ("without_basis", missing)):
        stats = {"observations": len(groups)}
        for key in ("display", "warn"):
            stats[key + "_uncertain_groups"] = 0
            stats[key + "_uncertain_sources"] = 0
        for (shown, state), samples in groups.items():
            answer = unanimous(samples)
            records.append(f"{rule}\t{shown}\t{state}\t-")
            answers.append(answer)
            for key in ("display", "warn"):
                if answer[key] is None:
                    stats[key + "_uncertain_groups"] += 1
                    stats[key + "_uncertain_sources"] += len(samples)
        report[label] = stats
    compare(records, answers)
    report["records_per_reader"] = 100001 + len(known) + len(missing)
    return report


def main():
    lines = (HERE / "examples.tsv").read_text(encoding="ascii").splitlines()
    examples = json.loads((HERE / "examples.json").read_bytes())
    require(len(examples) == len(lines) == 13, "example count")
    compare(lines, examples, "\r\n")
    invalid = ["", "up", "up\t1.20\tunknown", "up\t1.20\tunknown\t-\t-",
               "up\t0.00\tunknown\t-1.000", "even\t00.01\texact\t-",
               "up\t1e2\tunknown\t-", "up\tNaN\tunknown\t-", "up\t1,00\tunknown\t-",
               "up\t100.01\tunknown\t-", "up\t100.00\tunknown\t100.001",
               "up\t45.00\tunknown\t45.01", "up\t45.00\texact\t45.001",
               "up\t45.00\trounded\t45.000", "up\t99.95\tunknown\t99.955",
               "up\t 3.00\texact\t-", "even\t3.00\tmaybe\t-", "floor\t3.00\texact\t-"]
    compare(invalid, [{"error": "invalid"}] * len(invalid))
    result = {"examples": len(lines), "invalid_cases": len(invalid),
              "up": grid("up", ROUND_HALF_UP), "even": grid("even", ROUND_HALF_EVEN)}
    expected = HERE / "expected.json"
    require(result == json.loads(expected.read_bytes()), "reference mismatch")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
