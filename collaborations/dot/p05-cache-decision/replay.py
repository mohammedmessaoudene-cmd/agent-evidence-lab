"""Offline comparison for the declared P05 example rule. The output is conditional on the supplied trace."""
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import sqlite3
import tempfile

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[2] / "projects/P05_test_dossier"
PILOT = KIT / "pilot_r3/pilot_collect.py"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, obj):
    path.write_bytes((json.dumps(obj, indent=2) + "\n").encode())


def prepare(temp):
    folder = temp / "acquisition_gate"
    shutil.copytree(KIT / "acquisition_gate", folder)
    (temp / "pilot_r3").mkdir()
    shutil.copyfile(PILOT, temp / "pilot_r3/pilot_collect.py")
    require(digest(folder / "observer.py") == "1ef7711602a2293ad67a5c9f3451fa5c329d58c52a133265612ce2ea8aa01c30", "observer")
    require(digest(temp / "pilot_r3/pilot_collect.py") == "41bbc20cc82e8103db46619e39a29627c59aaca984223e2691d13ee084ea4e0e", "collector")
    require(digest(folder / "SYNTHETIC/manifest.json") == "0ac489930b94b30f5f14028c8c876294990581091d51370a50f74f2c96e1ec53", "fixture")
    observer = runpy.run_path(str(folder / "observer.py"))
    source = folder / "SYNTHETIC"
    observer["read_bundle"](source)
    return observer, source


def compare(folder, observer):
    manifest, logs = observer["read_bundle"](folder)
    checked = observer["inspect"](manifest, logs)
    require(checked["status"] == "STRUCTURALLY_LINKED" and checked["scope"] == "SYNTHETIC", "scope")
    threshold = manifest["low_below_uv"]
    responses = {item["id"]: item for item in logs["gateway"]["rows"]}
    decisions = {item["id"]: item for item in logs["decision"]["rows"]}
    conversions = {item["id"]: item for item in logs["acquisition"]["rows"]}
    publications = logs["publication"]["rows"]
    results = []
    for row in checked["rows"]:
        if row["origin"] != "CACHE":
            continue
        decision = decisions[row["decision"]]
        response = responses[decision["response"]]
        ids = row["declared_conversion_ids_for_request"]
        result = {"decision": row["decision"], "request": row["request"], "reference": row["reference"],
                  "recorded": decision["call"], "consumed": row["consumed_conversion_id"],
                  "fresh": None, "replayed": None, "status": "UNKNOWN"}
        if decision["rule_id"] != "example-low-v1":
            result["reason"] = "RULE_UNAVAILABLE"
        elif decision["call"] != ("LOW" if decision["input_uv"] < threshold else "NORMAL"):
            result["reason"] = "RECORDED_CALL_MISMATCH"
        elif row["reference"] == "UNKNOWN":
            result["reason"] = "REFERENCE_UNCERTAIN"
        elif len(ids) != 1:
            result["reason"] = "NO_UNIQUE_ACQUISITION"
        else:
            candidates = [p for p in publications if p["acq"] == ids[0]]
            earliest = min(response["t_ns"], decision["t_ns"] - decision["marker_error_ns"])
            if len(candidates) != 1 or candidates[0]["t_ns"] >= earliest:
                result["reason"] = "PUBLICATION_UNPROVEN_AT_RESPONSE"
            else:
                value = conversions[ids[0]]["uv"]
                replay = "LOW" if value < threshold else "NORMAL"
                result.update(fresh=ids[0], fresh_uv=value, replayed=replay,
                              publication_ns=candidates[0]["t_ns"])
                if replay == decision["call"]:
                    result["status"] = "UNCHANGED"
                elif replay == row["reference"]:
                    result["status"] = "CHANGE_MATCHES_REFERENCE"
                else:
                    result["status"] = "CHANGE_DISAGREES_WITH_REFERENCE"
        results.append(result)
    return results


def fixture(folder, value, acquired, published, extra, bounds, call, rule):
    manifest = json.loads((folder / "manifest.json").read_bytes())
    logs = {ref["id"]: json.loads((folder / ref["path"]).read_bytes()) for ref in manifest["artifacts"]}
    if value is not None:
        a1 = logs["acquisition"]["rows"][0]
        a2 = dict(a1, id="A2", seq=2, t_ns=acquired, trigger="Q2", uv=value)
        logs["acquisition"]["rows"].append(a2)
        if extra:
            logs["acquisition"]["rows"].append(dict(a2, id="A3", seq=3))
        if published is not None:
            p1 = logs["publication"]["rows"][0]
            logs["publication"]["rows"].append(dict(p1, id="P2", acq="A2", uv=value, t_ns=published))
    d = logs["decision"]["rows"][1]
    d.update(call=call, rule_id=rule)
    logs["witness"]["rows"][1].update(lower_uv=bounds[0], upper_uv=bounds[1])
    for ref in manifest["artifacts"]:
        path = folder / ref["path"]
        write_json(path, logs[ref["id"]])
        ref.update(bytes=path.stat().st_size, sha256=digest(path))
    write_json(folder / "manifest.json", manifest)


def run():
    cases = [
        ("missing", {}, "NO_UNIQUE_ACQUISITION"),
        ("earlier_publication", {"value": 121}, "CHANGE_MATCHES_REFERENCE"),
        ("same_call", {"value": 80}, "UNCHANGED"),
        ("threshold", {"value": 100}, "CHANGE_MATCHES_REFERENCE"),
        ("unpublished", {"value": 121, "published": None}, "PUBLICATION_UNPROVEN_AT_RESPONSE"),
        ("simultaneous", {"value": 121, "published": 51}, "PUBLICATION_UNPROVEN_AT_RESPONSE"),
        ("late", {"value": 121, "acquired": 53, "published": 54}, "PUBLICATION_UNPROVEN_AT_RESPONSE"),
        ("multiple", {"value": 121, "extra": True}, "NO_UNIQUE_ACQUISITION"),
        ("ambiguous", {"value": 121, "bounds": (99, 100)}, "REFERENCE_UNCERTAIN"),
        ("wrong_call", {"value": 121, "call": "NORMAL"}, "RECORDED_CALL_MISMATCH"),
        ("unknown_rule", {"value": 121, "rule": "different"}, "RULE_UNAVAILABLE"),
        ("disagrees", {"value": 121, "bounds": (78, 82)}, "CHANGE_DISAGREES_WITH_REFERENCE"),
        ("before_request", {"value": 121, "acquired": 49}, "REJECTED"),
    ]
    defaults = dict(value=None, acquired=50, published=50, extra=False, bounds=(118,122),
                    call="LOW", rule="example-low-v1")
    results = {}
    with tempfile.TemporaryDirectory() as scratch, sqlite3.connect(":memory:") as sql:
        temp = Path(scratch)
        observer, source = prepare(temp)
        for name, options, expected in cases:
            folder = temp / name
            shutil.copytree(source, folder)
            fixture(folder, **(defaults | options))
            try:
                row, = compare(folder, observer)
            except ValueError as error:
                if name != "before_request" or str(error) != "declared conversion predates request":
                    raise
                row = {"status": "REJECTED", "reason": str(error)}
            observed = row["reason"] if row["status"] == "UNKNOWN" else row["status"]
            require(observed == expected, name)
            if row.get("fresh") is not None:
                oracle, = sql.execute("SELECT CASE WHEN ? < ? THEN 'LOW' ELSE 'NORMAL' END",
                                      (row["fresh_uv"], 100)).fetchone()
                require(oracle == row["replayed"], "SQL discrepancy")
            results[name] = row
    return {"scope": "SYNTHETIC", "physical_test": "NOT_RUN",
            "tests": len(cases), "results": results}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
