"""A repeatable local FTS5 experiment. No downloads or external dependencies."""
from collections import Counter
from hashlib import sha256
from itertools import permutations, product
import importlib.util
import json
from pathlib import Path
import platform
from pydoc_data.topics import topics
import sqlite3
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("rank_window", HERE / "window.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)
TABLES = ("words", "stems")

def require(condition, name):
    if not condition:
        raise RuntimeError(name)

def source(ids, end=True, snapshot="v1"):
    return {"snapshot": snapshot, "ids": list(ids), "end": end}

def reference(left, right):
    """Exact integer cross products. Absent documents contribute zero."""
    a, b = [{x: 61+i for i, x in enumerate(seq)} for seq in (left, right)]
    best, den, top = 0, 1, []
    for x in sorted(a.keys() | b.keys()):
        if x in a and x in b:
            num, div = a[x]+b[x], a[x]*b[x]
        else:
            num, div = 1, a.get(x) or b[x]
        delta = num*den - best*div
        if delta > 0:
            best, den, top = num, div, [x]
        elif not delta:
            top.append(x)
    return top

def verify():
    lists = [p for n in range(4) for p in permutations("abc", n)]
    results = Counter()
    for a, b in product(lists, repeat=2):
        expected = reference(a, b)
        for i, j in product(range(len(a)+2), range(len(b)+2)):
            data = [source(a[:i], i>len(a)), source(b[:j], j>len(b))]
            state = checker.inspect(data)
            results[state["state"]] += 1
            if state["state"] == "complete":
                require(state["top"] == expected, "false certificate")
            else:
                require(state == {"state":"more"} and not all(s["end"] for s in data), "termination")
    bad = [[], [source("a")], [source("aa"), source("b")],
           [source("ab",1),source("")], [source([" "]),source("a")],
           [source(["x",3]),source("a")], [source("a"),source("b",True,"")],
           [source("a"),dict(source("a"),other=True)], [source(""),{}],
           [dict(source("a"),ids="a"),source("a")]]
    raw = [json.dumps(x).encode() for x in bad]
    raw.extend([b"", b"\xff", b"["*2000, b" "*1_048_577,
                b'[{"ids":[],"end":true,"snapshot":"v","end":true},{"ids":[],"end":true,"snapshot":"v"}]'])
    for line in raw:
        require(checker.decode(line)=={"state":"invalid"}, "input accepted")
    require(checker.inspect([source("ba",False),source("ca",False)]) == {"state":"more"}, "hidden tie")
    require(reference("ba","ca")==["a"] and reference("bac","cab")==["b","c"], "window witness")
    return {"lists":len(lists), "prefix_checks":dict(results), "rejected":len(raw)}

def build(con, items):
    for table, mode in zip(TABLES, ("unicode61","porter unicode61")):
        con.execute(f"CREATE VIRTUAL TABLE {table} USING fts5(id UNINDEXED, body, tokenize='{mode}')")
        con.executemany(f"INSERT INTO {table} VALUES (?,?)", items)
    con.commit()

def query(con, table, expr, limit=-1, offset=0):
    sql = (f"SELECT id FROM {table} WHERE {table} MATCH ? "
           f"ORDER BY bm25({table}),id COLLATE BINARY LIMIT ? OFFSET ?")
    return [x[0] for x in con.execute(sql, (expr,limit,offset))]

def measure(con, terms):
    expr = " OR ".join('"'+word+'"' for word in terms.split())
    pages, first, stop = 0, None, None
    inputs = [source([],False), source([],False)]
    con.execute("BEGIN")
    try:
        while not all(src["end"] for src in inputs):
            for table, src in zip(TABLES,inputs):
                if src["end"]:
                    continue
                page = query(con,table,expr,2,len(src["ids"]))
                pages += 1
                src["ids"].extend(page)
                src["end"] = len(page)<2
            if first is None:
                first = reference(*(src["ids"] for src in inputs))
            verdict = checker.inspect(inputs)
            if verdict["state"]=="complete" and stop is None:
                stop = pages,sum(len(s["ids"]) for s in inputs),verdict["top"]
        full = [query(con,table,expr) for table in TABLES]
        expected = reference(*full)
        require(full==[s["ids"] for s in inputs], "paging")
        require(stop and stop[2]==expected and verdict=={"state":"complete","top":expected}, "winner")
        return dict(query=terms, pages=pages, read=stop[0], rows=sum(map(len,full)), delivered=stop[1],
                    changed=first!=expected, ties=len(expected)>1, lengths=list(map(len,full)))
    finally:
        con.rollback()

def concurrent(folder, single):
    db = Path(folder) / ("stable.db" if single else "mixed.db")
    reader = sqlite3.connect(db)
    writer = sqlite3.connect(db)
    try:
        require(reader.execute("PRAGMA journal_mode=WAL").fetchone()[0]=="wal","WAL")
        reader.execute("CREATE TABLE epoch (value TEXT)")
        reader.execute("INSERT INTO epoch VALUES ('before')")
        build(reader,[("old","answer")])
        def capture(table):
            label, = reader.execute("SELECT value FROM epoch").fetchone()
            return source(query(reader,table,"answer"),True,label)
        reader.execute("BEGIN")
        a = capture(TABLES[0])
        if not single:
            reader.commit()
        with writer:
            writer.execute("UPDATE epoch SET value='after'")
            for table in TABLES:
                writer.execute(f"DELETE FROM {table}")
                writer.execute(f"INSERT INTO {table} VALUES ('new','answer')")
        if not single:
            reader.execute("BEGIN")
        b = capture(TABLES[1])
        reader.commit()
        new = [capture(t) for t in TABLES]
        require(all(s==source(["new"], True, "after") for s in new), "committed")
        check = checker.inspect([a,b])
        naive = reference(a["ids"],b["ids"])
        require(check==({"state":"complete","top":["old"]} if single else {"state":"restart"}),"snapshot")
        require(naive==(["old"] if single else ["new","old"]), "witness")
        return dict(unchecked=naive,checked=check)
    finally:
        writer.close()
        reader.close()

def run():
    terms = (HERE/"queries.txt").read_text(encoding="utf8").splitlines()
    require(len(terms)==len(set(terms))==40 and all(t.replace(" ","").isalpha() for t in terms), "query set")
    tests = verify()
    items = sorted(topics.items())
    digest = sha256(json.dumps(items,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
    db = sqlite3.connect(":memory:")
    try:
        build(db, items)
        rows = [measure(db,t) for t in terms]
    finally:
        db.close()
    with TemporaryDirectory() as folder:
        snapshots = {"one_transaction": concurrent(folder,True), "two_transactions": concurrent(folder,False)}
    summary = {key:sum(row[key] for row in rows) for key in ("pages","read","rows","delivered","changed","ties")}
    summary["early"] = sum(row["pages"]>row["read"] for row in rows)
    return dict(python=platform.python_version(),sqlite=sqlite3.sqlite_version,topics=len(items),
                corpus_sha256=digest, tests=tests, snapshots=snapshots, totals=summary, queries=rows)

if __name__ == "__main__":
    print(json.dumps(run(),ensure_ascii=True,indent=2,sort_keys=True))
