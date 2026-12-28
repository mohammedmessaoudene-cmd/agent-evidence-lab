"""Replay the published review projection without any network access."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2] / "projects/P02_corrections"
SOURCE = HERE / "observed.json"
BASELINE = HERE / "baseline.json"
REPO = "agentrust-io/cmcp"
PR = 851
REVIEWERS = ("noah-ing", "drk-ram")
STATES = {-1: "CHANGES_REQUESTED", 0: "NO_FORMAL_REVIEW_ON_THIS_SHA", 1: "APPROVED"}
CODES = {state: code for code, state in STATES.items() if code}
PINNED = {
    "p02/__init__.py": "c3b79a5e5f8fba00d6ffa4ea8a5d413082aaca01",
    "p02/engine.py": "8751f11e73559309af4f2f60cc6822941364451b",
    "p02/wire.py": "55227ebabf05d30214675e34fa2245859a375c36",
    "node_peer.mjs": "9bf7de9b13a58cc49304e779d792d9b2ceea7407",
}
LATEST = """
SELECT id, state
FROM reviews
WHERE login = ? AND sha = ? AND state IN ('APPROVED', 'CHANGES_REQUESTED')
ORDER BY submitted_at DESC, id DESC
LIMIT 1
"""


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_inputs():
    require(hashlib.sha256(BASELINE.read_bytes()).hexdigest() ==
            "b2d2a66534d9fc2a3abda1d6ef84d05a766bc419ea63f310dc72d2a21e186d9d", "Baseline changed")
    require(hashlib.sha256(SOURCE.read_bytes()).hexdigest() ==
            "0c73ccbc04d414924ca2474ff9bb7404b4ab6fd057e90a6992fea2741c5fe002", "Observation changed")
    return json.loads(BASELINE.read_bytes()), json.loads(SOURCE.read_bytes())


def verify_code(project):
    for name, expected in PINNED.items():
        raw = (project / "src" / name).read_bytes()
        identity = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        require(identity == expected, f"Unexpected source bytes for {name}")


def time_key(value):
    require(isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", value),
            "Expected a UTC timestamp from GitHub")
    datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    return value


def projection(data, observed_through):
    require(data["schema"] == 1 and data["repo"] == REPO and data["number"] == PR,
            "Unexpected review source")
    pull = data["pull"]
    require(pull["url"] == f"https://github.com/{REPO}/pull/{PR}", "Unexpected PR URL")
    head = pull["headRefOid"]
    require(re.fullmatch(r"[0-9a-f]{40}", head), "Missing exact head SHA")
    indexed = {}
    for review in data["reviews"]:
        review_id = review["id"]
        require(type(review_id) is int and review_id > 0 and review_id not in indexed,
                "Invalid or duplicate review identity")
        require(review["url"] == f"{pull['url']}#pullrequestreview-{review_id}", "Unexpected review URL")
        require(re.fullmatch(r"[0-9a-f]{40}", review["commit_id"]), "Missing review SHA")
        require(time_key(review["submitted_at"]) <= observed_through, "Future review in capture")
        require(review["state"] in (*CODES, "COMMENTED", "DISMISSED"), "Unrecognized public review state")
        indexed[review_id] = review
    return head, indexed


def decide(rows, head, folder, project):
    from p02.engine import Engine
    from p02.wire import canonical

    def peer(common, command, **data):
        request = dict(common, command=command, **data)
        run = subprocess.run(["node", str(project / "src/node_peer.mjs")],
                             input=canonical(request), capture_output=True, timeout=20)
        require(run.returncode == 0 and not run.stderr, "Node peer failed")
        return json.loads(run.stdout)

    fixture = {
        "leaves": {name: {"issuer": "local-review-projector", "revision": 0, "value": 0,
                          "unit": "formal-review-state"} for name in REVIEWERS},
        "nodes": {},
        "decisions": {f"decision_{name}": {"node": name, "owner": "local-replay-peer", "threshold": 1,
                                          "policy": "ge-v1"} for name in REVIEWERS},
        "graph_complete": True,
        "membership_closed": False,
        "cutoff": f"cmcp-{PR}-{head}",
        "data_kind": "PUBLIC_REVIEW_PROJECTION",
    }
    common = {"fixture": fixture, "store_path": str(folder / "peer.json")}
    engine = Engine(folder / "engine.sqlite", fixture)
    sql = sqlite3.connect(":memory:")
    receipts = []
    try:
        sql.execute("CREATE TABLE reviews(id INTEGER PRIMARY KEY, login TEXT, sha TEXT, "
                    "submitted_at TEXT, state TEXT)")
        sql.executemany("INSERT INTO reviews VALUES(?,?,?,?,?)",
                        [(r["id"], r["login"], r["commit_id"], r["submitted_at"], r["state"])
                         for r in rows])
        ordering = sorted(rows, key=lambda r: (r["submitted_at"], r["id"]))
        revisions = {name: [None] for name in REVIEWERS}
        for review in ordering:
            name, review_id, state = review["login"], review["id"], review["state"]
            if name not in REVIEWERS or review["commit_id"] != head or state not in CODES:
                continue
            revisions[name].append(review_id)
            change = {"leaf": name, "revision": len(revisions[name]) - 1, "value": CODES[state]}
            event = f"public-review-{review_id}"
            packet = engine.correction(event, "local-review-projector", [change])
            require(engine.ingest(packet) == "APPLIED", "P02 failed to ingest public metadata")
            require(peer(common, "apply", envelope=packet, registry=engine.registry)["status"] == "APPLIED",
                    "Node peer failed to ingest public metadata")
            envelope = peer(common, "receipt", event_id=event, decision_id=f"decision_{name}")["envelope"]
            require(engine.accept_receipt(envelope, replay=True) == "LOCAL_REPLAY",
                    "P02 failed to reread the peer receipt")
            receipts.append(review_id)

        decisions = {}
        outputs = engine.outputs()
        for name in REVIEWERS:
            output = outputs[f"decision_{name}"]
            latest = sql.execute(LATEST, (name, head)).fetchone()
            comparison = latest or (None, STATES[0])
            revision = output["frontier"][name]["revision"]
            observed = (revisions[name][revision], STATES[output["score"]])
            require(observed == comparison and output["outcome"] == (comparison[1] == "APPROVED"),
                    "P02 and SQL disagree on the current head")
            decisions[name] = {"review_id": comparison[0], "state": comparison[1]}
        return decisions, receipts
    finally:
        sql.close()
        engine.close()


def evaluate(frozen, source, folder, project):
    freeze_time = time_key(frozen["frozen_utc"])
    source_time = time_key(source.get("retrieved_utc", freeze_time))
    require(source_time >= freeze_time, "Capture predates the freeze")
    _, baseline = projection(frozen, freeze_time)
    head, rows = projection(source, source_time)
    require(all(rows.get(identity) == review for identity, review in baseline.items()),
            "Frozen history changed; the prospective comparison is suspended")
    require(not any(r["login"] in REVIEWERS and r["commit_id"] == head and r["state"] == "DISMISSED"
                    for r in rows.values()), "A current-head review was dismissed; manual scope check required")
    candidates = sorted(r["id"] for r in rows.values()
                        if r["id"] not in baseline and r["submitted_at"] > freeze_time
                        and r["login"] == REVIEWERS[0] and r["commit_id"] == head and r["state"] in CODES)
    decisions, receipts = decide(rows.values(), head, folder, project)
    pull = source["pull"]
    return {
        "retrieved_utc": source_time,
        "head": head,
        "pull_state": pull["state"],
        "github_aggregate_review_decision": pull["reviewDecision"],
        "qualifying_review_ids": candidates,
        "p02_and_sqlite": decisions,
        "verified_local_peer_review_ids": receipts,
        "external_p02_usage": "NOT_OBSERVED",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=PROJECT)
    parser.add_argument("--deps", type=Path)
    args = parser.parse_args()
    project = args.project.resolve()
    verify_code(project)
    dependencies = args.deps or project / ".local/deps"
    sys.path[:0] = [str(project / "src"), str(dependencies.resolve())]
    frozen, source = load_inputs()
    with TemporaryDirectory() as tmp:
        result = evaluate(frozen, source, Path(tmp), project)
    require(result["qualifying_review_ids"] == [6231539329], "Unexpected target review")
    require(result["p02_and_sqlite"] == {
        "noah-ing": {"review_id": 6231539329, "state": "APPROVED"},
        "drk-ram": {"review_id": 6205295516, "state": "APPROVED"},
    }, "Unexpected decision pair")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
