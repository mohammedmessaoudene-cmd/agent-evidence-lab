"""Read Overlap Lab. Offline, conditional past-state witness for two sources."""
import json
import sys

MAX_LINE = 65536
FIELDS = {"source","epoch","revision","value","start","finish","linearizable","advances"}

def label(x):
    return type(x) is str and 0 < len(x) <= 1024 and bool(x.strip()) and x.isascii() and x.isprintable()

def decide(rows):
    """The caller attests ordering and service guarantees. Never licenses a write."""
    if type(rows) is not list or len(rows) != 3:
        return {"state":"invalid"}
    for row in rows:
        if type(row) is not dict or set(row) != FIELDS:
            return {"state":"invalid"}
        if not all(label(row[k]) for k in ("source","epoch","value")):
            return {"state":"invalid"}
        if not all(type(row[k]) is int and 0 <= row[k] <= 2**63-1
                   for k in ("revision","start","finish")) or row["start"] >= row["finish"]:
            return {"state":"invalid"}
        if not all(type(row[k]) is bool for k in ("linearizable","advances")):
            return {"state":"invalid"}
    a,b,c = rows
    if a["source"] != c["source"] or a["source"] == b["source"]:
        return {"state":"unknown","reason":"sources"}
    if a["finish"] >= b["start"] or b["finish"] >= c["start"]:
        return {"state":"unknown","reason":"order"}
    if not all(x["linearizable"] for x in rows) or not (a["advances"] and c["advances"]):
        return {"state":"unknown","reason":"contract"}
    if a["epoch"] != c["epoch"]:
        return {"state":"unknown","reason":"epoch"}
    if a["revision"] != c["revision"]:
        return {"state":"unknown","reason":"revision"}
    if a["value"] != c["value"]:
        return {"state":"unknown","reason":"conflict"}
    return {"state":"coexisted","at":"middle_read","pair":[a["value"], b["value"]]}

def unique(fields):
    d = dict(fields)
    if len(d) != len(fields):
        raise ValueError("duplicate")
    return d

def decode(raw):
    if len(raw) <= MAX_LINE:
        try:
            return decide(json.loads(raw.decode("utf-8"),object_pairs_hook=unique))
        except (ValueError, RecursionError):
            pass
    return {"state":"invalid"}

if __name__ == "__main__":
    while line := sys.stdin.buffer.readline(MAX_LINE+1):
        answer = decode(line)
        if len(line) > MAX_LINE:
            while line and not line.endswith(b"\n"):
                line = sys.stdin.buffer.readline(MAX_LINE+1)
        print(json.dumps(answer,separators=(",",":")),flush=True)
