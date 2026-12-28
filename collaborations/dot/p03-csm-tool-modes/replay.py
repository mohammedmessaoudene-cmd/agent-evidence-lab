"""Compare four pinned CSM partitions and replay the affected SQL on local copies."""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sqlite3
from zipfile import ZipFile

from pyarrow import parquet


FILES = {
    "oracle": "1b5948db2db3cc0dc643f7fddcbb90c2ac09489615f369b4fe3abbdcd484d697",
    "plus_5_tools": "162ce6b2181f1bdb7cd25e161983bb1763da68546409d5fa70ec8a3d18e71abf",
    "plus_10_tools": "ad1ed9f8d859c8a9512ce3b13b6145188def2b124c37b61259da028790044194",
    "plus_15_tools": "2d1d6a5f556fedc23ee30943b4a542c9f533db237ced0ef07572c4d9c3cee4dd",
    "gym_dbs": "d947543d4fba1aabc4aade73d3df955114187b7a94da7ac825c4c31169ddab47",
}
THOMAS = "task_20251210_183114_382_99ba2325_071a72ab"
WITNESS = "task_20260121_163208_054_1afb323a_7f40ee66"


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def verified(path, key):
    raw = path.read_bytes()
    check(sha256(raw).hexdigest() == FILES[key], key)
    return raw


def index(rows):
    result = {}
    for row in rows:
        key = row["task_id"]
        check(row["domain"] == "csm" and key and key not in result, "CSM key")
        result[key] = row
    return result


def ordered_checks(row):
    return json.loads(row["verifiers"])


def effective(checks):
    # The executor stores the last result for each name, with a positional fallback.
    return {c["name"] or f"verifier_{i}": c for i, c in enumerate(checks, 1)}


def rule(c):
    return (c["verifier_type"], c["gym_name"], c["validation_config"])


def multiset(checks, full=False):
    return Counter(json.dumps(c if full else rule(c), sort_keys=True) for c in checks)


def compare(base, other, previous, extra):
    common = sorted(base.keys() & other.keys())
    report = {
        "paired": len(common), "missing": sorted(base.keys() - other.keys()),
        "extra": sorted(other.keys() - base.keys()), "positions_changed": 0,
        "other_fields": {}, "changed_lists": [], "changed_multisets": [],
        "changed_rules": {}, "lost_tools": {}, "duplicate_tools": [],
        "removed_repetitions": {}, "order_only": [],
        "different_added_count": {}, "not_nested": [],
    }
    old_pos = {k: i for i, k in enumerate(base)}
    new_pos = {k: i for i, k in enumerate(other)}
    for key in common:
        left, right = base[key], other[key]
        report["positions_changed"] += old_pos[key] != new_pos[key]
        fields = sorted(k for k in left if k not in ("selected_tools", "verifiers")
                        and left[k] != right[k])
        if fields:
            report["other_fields"][key] = fields
        source, target = set(left["selected_tools"]), set(right["selected_tools"])
        if source - target:
            report["lost_tools"][key] = sorted(source - target)
        if len(target) != len(right["selected_tools"]):
            report["duplicate_tools"].append(key)
        if len(target - source) != extra:
            report["different_added_count"][key] = len(target - source)
        if key in previous and not set(previous[key]["selected_tools"]) <= target:
            report["not_nested"].append(key)
        a, b = ordered_checks(left), ordered_checks(right)
        if a != b:
            report["changed_lists"].append(key)
        before_all, after_all = multiset(a, full=True), multiset(b, full=True)
        check((before_all != after_all) == (multiset(a) != multiset(b)), "labels")
        if before_all != after_all:
            report["changed_multisets"].append(key)
        elif a != b:
            report["order_only"].append(key)
        old, new = effective(a), effective(b)
        if before_all != after_all and old == new:
            check(before_all.keys() == after_all.keys() and not (after_all - before_all),
                  "repeated checks")
            report["removed_repetitions"][key] = len(a) - len(b)
        if old != new:
            check(old.keys() == new.keys(), "changed keys")
            changes = []
            for name in old:
                if old[name] != new[name]:
                    before = old[name]["validation_config"]
                    after = new[name]["validation_config"]
                    value = before["expected_value"]
                    check(type(value) is str and type(after["expected_value"]) is int
                          and value == str(after["expected_value"]), "expected type")
                    check(old[name] == dict(new[name], validation_config=before)
                          and before == dict(after, expected_value=value), "type only")
                    check(before["comparison_type"] == "equals"
                          and old[name]["verifier_type"] == "database_state", "rule")
                    changes.append(name)
            check(len(changes) == len(old), "mixed change")
            report["changed_rules"][key] = changes
    return report


def read_seed(archive, row):
    config, = json.loads(row["gym_servers_config"])
    data = archive.read(config["seed_database_file"]).decode().replace("\r\n", "\n")
    tables = re.findall(r"^INSERT INTO (\w+) \(([^)]+)\) VALUES$", data, re.M)
    check(len(tables) == len(dict(tables)) == 17, "seed tables")
    db = sqlite3.connect(":memory:")
    for table, columns in tables:
        names = columns.split(", ")
        check(all(re.fullmatch(r"[a-z][a-z0-9_]*", x) for x in names), "columns")
        types = [f'"{x}" INTEGER' if x.endswith("_id") else f'"{x}" TEXT' for x in names]
        db.execute(f'CREATE TABLE "{table}" ({", ".join(types)})')
    db.executescript(data)
    db.execute("PRAGMA query_only=ON")
    return db


def evaluate(db, rows):
    rules = [effective(ordered_checks(row)) for row in rows]
    actual = {}
    for name, item in rules[0].items():
        query = item["validation_config"]["query"]
        check(query.strip().upper().startswith("SELECT"), "read-only SELECT")
        (value,), = db.execute(query).fetchall()
        check(type(value) is int, "scalar integer")
        actual[name] = value
    counts = []
    for mode in rules:
        check(mode.keys() == actual.keys(), "rule names")
        counts.append(sum(actual[k] == item["validation_config"]["expected_value"]
                          for k, item in mode.items()))
    normalized = sum(actual[k] == int(c["validation_config"]["expected_value"])
                     for k, c in rules[0].items())
    check(all(n == normalized for n in counts[1:]), "numeric control")
    return {"actual": actual, "passed": counts, "total": len(actual),
            "normalized_oracle": normalized,
            "all_passed": [count == len(actual) for count in counts]}


def witness(seed, rows):
    results = {"initial": evaluate(seed, rows)}
    for state, location, price in [("price_only", 55, 99108), ("both", 903, 99108),
                                   ("location_only", 903, 2537), ("restored", 55, 2537)]:
        with closing(sqlite3.connect(":memory:")) as db:
            seed.backup(db)
            check(db.execute("UPDATE user SET location_id=? WHERE user_id=55", (location,)).rowcount == 1,
                  "user")
            check(db.execute("UPDATE contract SET contract_price=? WHERE contract_id=101", (price,)).rowcount == 1,
                  "contract")
            db.execute("PRAGMA query_only=ON")
            results[state] = evaluate(db, rows)
    check(results["restored"] == results["initial"] == evaluate(seed, rows), "initial state")
    return results


def negative_controls(base):
    row = base[THOMAS]
    checks = ordered_checks(row)
    reverse = dict(reversed(list(base.items())))
    check(compare(base, reverse, base, 0)["changed_rules"] == {}, "row order")
    renamed = dict(row, task_id="other")
    check(compare({THOMAS: row}, index([renamed]), base, 0)["missing"] == [THOMAS], "key")
    try:
        index([row, row])
    except ValueError:
        pass
    else:
        raise ValueError("duplicate key")
    altered = ordered_checks(row)
    altered[0]["validation_config"]["query"] += " "
    check(multiset(altered) != multiset(checks), "query")
    reduced = dict(row, selected_tools=row["selected_tools"][1:])
    check(compare({THOMAS: row}, index([reduced]), base, 0)["lost_tools"], "tool loss")
    check(effective(checks) == effective(list(reversed(checks))), "order only")
    twin = dict(checks[0], validation_config=altered[0]["validation_config"])
    check(effective([checks[0], twin]) != effective([twin, checks[0]]), "last name wins")
    return 7


def run(paths):
    tables = []
    for key, path in zip(list(FILES)[:4], paths[:4]):
        table = parquet.read_table(BytesIO(verified(path, key)))
        check(not tables or table.schema == tables[0].schema, "schema")
        tables.append(table)
    indexed = [index(t.to_pylist()) for t in tables]
    base = indexed[0]
    check(len(base) == 103 and list(base)[45] == THOMAS, "oracle")
    comparisons = {}
    for i, extra in enumerate((5, 10, 15), 1):
        comparisons[extra] = compare(base, indexed[i], indexed[i-1], extra)
    affected = set(comparisons[5]["changed_rules"])
    check(all(set(r["changed_rules"]) == affected and not r["other_fields"]
              for r in comparisons.values()), "affected sets")
    for key in affected:
        check(all(effective(ordered_checks(t[key])) == effective(ordered_checks(indexed[1][key]))
                  for t in indexed[2:]), "different enriched rules")
    check(all(t[THOMAS]["verifiers"] == base[THOMAS]["verifiers"] for t in indexed), "Thomas")
    initial = {}
    with ZipFile(BytesIO(verified(paths[-1], "gym_dbs"))) as archive:
        for key in sorted(affected):
            rows = [t[key] for t in indexed]
            with closing(read_seed(archive, rows[0])) as db:
                initial[key] = evaluate(db, rows)
                if key == WITNESS:
                    states = witness(db, rows)
    nested = {}
    for i, left in enumerate(indexed[1:], 1):
        for j, right in enumerate(indexed[i+1:], i+1):
            nested[f"{i*5}_to_{j*5}"] = {
                key: sorted(set(left[key]["selected_tools"]) - set(right[key]["selected_tools"]))
                for key in sorted(left.keys() & right.keys())
                if not set(left[key]["selected_tools"]) <= set(right[key]["selected_tools"])
            }
    return {"files_sha256": FILES, "modes": list(FILES)[:4], "rows": [len(t) for t in indexed],
            "enriched_tool_losses": nested,
            "comparisons": comparisons, "initial": initial, "witness": states,
            "thomas": {"positions": [list(t).index(THOMAS) for t in indexed],
                       "tool_counts": [len(t[THOMAS]["selected_tools"]) for t in indexed]},
            "negative_controls": negative_controls(base), "scope": "offline SQLite, no MCP"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in FILES:
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    print(json.dumps(run([getattr(args, key) for key in FILES]), indent=2, sort_keys=True))
