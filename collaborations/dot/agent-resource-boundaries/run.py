"""Run the three local experiments and compare all results with the frozen output."""
from pathlib import Path
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SUITES = {
    "capacity": ("01", "06", "07", "10", "18"),
    "coordination": ("02", "03", "04", "05", "13", "14", "17"),
    "bench": ("08", "09", "11", "12", "15", "16"),
}


def unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("Repeated key " + key)
        result[key] = value
    return result


def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False)


def measure():
    observed = {}
    for suite, expected in SUITES.items():
        cmd = [sys.executable, "-I", "-B", "-S", "-X", "utf8"]
        if sys.flags.optimize:
            cmd.append("-O")
        proc = subprocess.run(cmd + [str(ROOT / (suite + ".py"))],
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              timeout=120, check=True)
        result = json.loads(proc.stdout, object_pairs_hook=unique)
        if sorted(result) != list(expected) or set(observed).intersection(result):
            raise ValueError("Unexpected identifiers in " + suite)
        if any(not isinstance(v,dict) or not v for v in result.values()):
            raise ValueError("Missing measurements in " + suite)
        observed.update(result)
    if sorted(observed) != [f"{i:02d}" for i in range(1,19)]:
        raise ValueError("Incomplete coverage")
    return observed


if __name__ == "__main__":
    observed = measure()
    if sys.argv[1:] == ["--json"]:
        print(json.dumps(observed, sort_keys=True, indent=2, allow_nan=False))
    elif not sys.argv[1:]:
        expected = json.loads((ROOT / "expected.json").read_bytes(), object_pairs_hook=unique)
        if canonical(observed) != canonical(expected):
            changed = [k for k in set(observed) | set(expected)
                       if canonical(observed.get(k)) != canonical(expected.get(k))]
            raise SystemExit("Different results in " + ", ".join(sorted(changed)))
        print("18/18 synthetic experiments match the reference output.")
    else:
        raise SystemExit("Usage: run.py [--json]")
