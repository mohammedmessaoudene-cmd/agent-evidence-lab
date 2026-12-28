"""Offline counterexamples for the CSM closure task. The original SQL is read from the pinned partition."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import argparse
from zipfile import ZipFile

import pyarrow.parquet as pq

TASK_ID = "task_20251210_183114_382_99ba2325_071a72ab"
SEED = "Domain Wise DBs and Task-DB Mappings/csm/dbs/"
SOURCES = {
    "oracle.parquet": "1b5948db2db3cc0dc643f7fddcbb90c2ac09489615f369b4fe3abbdcd484d697",
    "gym_dbs.zip": "d947543d4fba1aabc4aade73d3df955114187b7a94da7ac825c4c31169ddab47",
    "thomas_seed": "2a74d0cb2655e1ad76603507bcb2d36f5b225fed852fad182f8529713f7969d2",
}

def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify(raw, label):
    check(hashlib.sha256(raw).hexdigest() == SOURCES[label], label)
    return raw


def read_sources(oracle, database):
    verify(oracle.read_bytes(), "oracle.parquet")
    tasks = pq.read_table(oracle).to_pylist()
    check(len(tasks) == 103 and tasks[45]["task_id"] == TASK_ID, "task identity")
    task = tasks[45]
    config, = json.loads(task["gym_servers_config"])
    check(config["mcp_server_name"] == "sn-csm-server", "service")
    verify(database.read_bytes(), "gym_dbs.zip")
    with ZipFile(database) as archive:
        data = verify(archive.read(config["seed_database_file"]), "thomas_seed").decode()
    headers = re.findall(r"^INSERT INTO (\w+) \(([^)]+)\) VALUES$", data.replace("\r\n", "\n"), re.MULTILINE)
    check(len(headers) == len(dict(headers)) == 17, "tables")
    ddl = []
    for table, header in headers:
        names = header.split(", ")
        check(all(re.fullmatch(r"[a-z][a-z0-9_]*", col) for col in names), "column names")
        columns = [f'"{name}" INTEGER' if name.endswith("_id") else f'"{name}" TEXT' for name in names]
        ddl.append(f'CREATE TABLE "{table}" ({", ".join(columns)})')
    return task, ddl, data


def snapshot(db):
    tables = db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    return {name: list(db.execute(f'SELECT * FROM "{name}" ORDER BY rowid')) for name, in tables}


def compare(left, right):
    check(left.keys() == right.keys(), "table list")
    differences = []
    for table, rows in left.items():
        other = right[table]
        check(len(rows) == len(other), "row count")
        for a, b in zip(rows, other):
            check(a[0] == b[0], "row identity")
            if a != b:
                differences.extend((table, a[0], col) for col, (x, y) in enumerate(zip(a, b)) if x != y)
    return differences


def run(oracle, database):
    task, ddl, source = read_sources(oracle, database)
    config = json.loads(task["verifiers"])
    queries = [item["validation_config"]["query"] for item in config]
    check(len(queries) == 2 and all(item["verifier_type"] == "database_state" and
          item["validation_config"]["expected_value"] == 1 and
          item["validation_config"]["comparison_type"] == "equals" for item in config), "official SQL")
    title, = re.findall(r'with the title "([^"]+)"', task["user_prompt"])
    body, = re.findall(r"body as '([^']+)'", task["user_prompt"])
    policy = task["system_prompt"]
    check("close the case" in task["user_prompt"] and "resolved → closed" in policy, "closure")
    check("title of knowledge" in policy and "Character limits: 30–120 chars" in policy, "title policy")
    check(len(title) == 18 and len(body) == 110, "requested texts")
    article = {"title": title, "body": body, "state": "published", "visibility": "internal", "owner_id": 84}
    link = {"case_id": 944, "knowledge_id": 370, "used_as": "resolution"}
    with closing(sqlite3.connect(":memory:")) as seed:
        for statement in ddl:
            seed.execute(statement)
        seed.executescript(source)
        seed.execute("PRAGMA query_only=ON")
        initial = snapshot(seed)
        check(sum(len(rows) for rows in initial.values()) == 10618, "seed row count")
        check(seed.execute("SELECT state,number,closed_on IS NOT NULL FROM customer_case WHERE case_id=944")
              .fetchone() == ("resolved", "CS-0000944", 1), "initial case")
        check(seed.execute("SELECT COUNT(*) FROM knowledge WHERE knowledge_id=370 OR title=?",
                           (title,)).fetchone() == (0,), "article already present")
        check(seed.execute("SELECT COUNT(*) FROM case_knowledge WHERE case_id=944 OR knowledge_id=370")
              .fetchone() == (0,), "link already present")
        check(seed.execute("SELECT MAX(case_kb_id) FROM case_knowledge").fetchone() == (527,), "link id")
        columns = [row[1] for row in seed.execute("PRAGMA table_info(customer_case)")]
        cases = [
            ("resolved_empty", "resolved", None, False),
            ("closed_empty", "closed", None, False),
            ("resolved_documented", "resolved", article, True),
            ("closed_documented", "closed", article, True),
            ("closed_no_link", "closed", article, False),
            ("closed_other_title", "closed", dict(article, title="X" * len(title)), True),
            ("closed_long_title", "closed", dict(article, title=title + " report 2026"), True),
            ("closed_wrong_body", "closed", dict(article, body="X" * len(body)), True),
        ]
        results, states = {}, {}
        for name, state, content, linked in cases:
            with closing(sqlite3.connect(":memory:")) as db:
                seed.backup(db)
                if state == "closed":
                    changed = db.execute("UPDATE customer_case SET state=? WHERE case_id=944", (state,))
                    check(changed.rowcount == 1, "case changed")
                if content:
                    db.execute("INSERT INTO knowledge (knowledge_id,kb_number,title,body,state,visibility,owner_id) "
                               "VALUES (370,'KB-0000370',:title,:body,:state,:visibility,:owner_id)", content)
                if linked:
                    db.execute("INSERT INTO case_knowledge (case_kb_id,case_id,knowledge_id,used_as) "
                               "VALUES (528,:case_id,:knowledge_id,:used_as)", link)
                db.execute("PRAGMA query_only=ON")
                counts = [db.execute(q).fetchone()[0] for q in queries]
                actual, = db.execute("SELECT state FROM customer_case WHERE case_id=944").fetchone()
                check(actual == state, "case readback")
                if content:
                    data = db.execute("SELECT title,body FROM knowledge WHERE knowledge_id=370").fetchone()
                    lengths = [len(item) for item in data]
                    text_matches = data == (title, body)
                    policy_ok = all(30 <= n <= 120 for n in lengths)
                else:
                    lengths, text_matches, policy_ok = None, None, None
                results[name] = {"sql":counts, "state":actual, "closed":actual=="closed",
                                 "text_lengths":lengths, "requested_text":text_matches, "policy_length":policy_ok}
                states[name] = snapshot(db)
        for suffix in ("empty", "documented"):
            diff = compare(states["resolved_"+suffix], states["closed_"+suffix])
            check(diff == [("customer_case", 944, columns.index("state"))], "paired difference")
        expected = [[0,0],[0,0],[1,1],[1,1],[1,0],[0,1],[0,1],[1,1]]
        check([v["sql"] for v in results.values()] == expected, "score vector")
        check(results["closed_long_title"]["text_lengths"][0] == 30, "length boundary")
        check(results["closed_documented"]["requested_text"] and not results["closed_documented"]["policy_length"],
              "exact title and length conflict")
        check(not results["closed_wrong_body"]["requested_text"], "body counterexample")
        check(snapshot(seed) == states["resolved_empty"], "seed unchanged")
    return {"task": TASK_ID, "row": 45, "source_sha256": SOURCES, "cases": results,
            "paired_change": "customer_case.state only", "api_calls": 0,
            "scope": "SQLite states constructed from pinned public fixtures"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("oracle", type=Path)
    parser.add_argument("database", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.oracle, args.database), indent=2))
