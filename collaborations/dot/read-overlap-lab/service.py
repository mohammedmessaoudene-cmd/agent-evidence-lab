"""Local lab endpoint. Run via lab.py in a fresh temporary directory."""
import json
from pathlib import Path
import sqlite3
import sys

def main():
    db = Path("state.db")
    with db.open("xb"):
        pass
    con = sqlite3.connect(db)
    try:
        if con.execute("PRAGMA journal_mode=WAL").fetchone()[0] != "wal":
            raise RuntimeError("WAL required")
        con.execute("PRAGMA synchronous=NORMAL")
        con.execute("CREATE TABLE state (id INTEGER PRIMARY KEY, v INTEGER, revision INTEGER)")
        con.execute("INSERT INTO state VALUES (1,0,0)")
        con.commit()
        print("ready",flush=True)
        for raw in sys.stdin:
            op = json.loads(raw)
            if op not in ("read","flip","clear"):
                raise ValueError("command")
            if op != "read":
                with con:
                    if op == "flip":
                        con.execute("UPDATE state SET v=1-v, revision=revision+1 WHERE id=1")
                    else:
                        con.execute("UPDATE state SET v=0, revision=revision+1 WHERE id=1")
            pair = con.execute("SELECT v, revision FROM state WHERE id=1").fetchone()
            print(json.dumps(pair),flush=True)
    finally:
        con.close()

if __name__ == "__main__":
    main()
