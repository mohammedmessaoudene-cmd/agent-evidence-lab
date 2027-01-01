"""Two-process read experiment. CPython 3.11+, standard library only."""
from contextlib import contextmanager
from itertools import product, combinations_with_replacement
from pathlib import Path
from tempfile import TemporaryDirectory
import importlib.util
import json
import sqlite3
import subprocess
import sys
import time

D = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("overlap",D/"overlap.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
decide = module.decide

def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)

class Reader:
    def __init__(self, proc, con, name, epoch):
        self.proc, self.con, self.name, self.epoch = proc, con, name, epoch
        self.last = self.audit()

    def audit(self):
        return list(self.con.execute("SELECT v, revision FROM state WHERE id=1").fetchone())

    def call(self, op):
        self.proc.stdin.write(json.dumps(op)+"\n")
        self.proc.stdin.flush()
        result = json.loads(self.proc.stdout.readline())
        v,r = self.last
        wanted = self.last if op=="read" else [0 if op=="clear" else 1-v, r+1]
        require(result == wanted and result == self.audit(), "reply vs independent connection")
        self.last = result
        return result

    def read(self, start):
        v,r = self.call("read")
        return dict(source=self.name,epoch=self.epoch,revision=r,value=str(v),
                    start=start,finish=start+1,linearizable=True,advances=True)

@contextmanager
def worker(name, epoch="first"):
    with TemporaryDirectory() as tmp:
        cmd = [sys.executable,"-I","-B","-S","-X","utf8",str(D/"service.py")]
        with subprocess.Popen(cmd,cwd=tmp,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              text=True,encoding="utf8") as p:
            try:
                require(p.stdout.readline().strip()=="ready","worker startup")
                db = Path(tmp)/"state.db"
                audit = sqlite3.connect(db.as_uri()+"?mode=ro",uri=True)
                try:
                    yield Reader(p,audit,name,epoch)
                finally:
                    audit.close()
            finally:
                p.stdin.close()
                try:
                    p.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()
                    raise
                require(p.returncode==0,"worker exit")

def schedule():
    for n in range(5):
        for gaps in combinations_with_replacement(range(4),n):
            for sides in product("AB",repeat=n):
                groups = [""]*4
                for gap,side in zip(gaps,sides):
                    groups[gap]+=side
                yield groups

def bits(x,y):
    return (int(x["value"]),int(y["value"]))

def same(x,y):
    return all(x[k]==y[k] for k in ("source","epoch","revision","value"))

def grid():
    names = {"common":1,"AB":2,"AAB":3,"ABA_value":3,"ABA_revision":3,"ABAB_revision":4}
    stats = {k:dict(reads_per_case=v,accepted=0,abstained=0,missed_existing=0,
                    never_coexisted=0,wrong_at_B=0,changed_by_delivery=0) for k,v in names.items()}
    gains = cases = 0
    witnesses = {}
    mirror = sqlite3.connect(":memory:")
    mirror.execute("CREATE TABLE pair (a INTEGER,b INTEGER)")
    mirror.execute("INSERT INTO pair VALUES (0,0)")
    def whole():
        return mirror.execute("SELECT a,b FROM pair").fetchone()
    try:
        with worker("A") as a, worker("B") as b:
            require(a.proc.pid!=b.proc.pid,"processes")
            services = {"A":a,"B":b}
            for gaps in schedule():
                cases+=1
                for x in (a,b):
                    x.call("clear")
                mirror.execute("UPDATE pair SET a=0,b=0")
                states = [(0,0)]
                def apply(group):
                    for key in group:
                        services[key].call("flip")
                        mirror.execute("UPDATE pair SET a=1-a" if key=="A" else "UPDATE pair SET b=1-b")
                        pair = a.audit()[0],b.audit()[0]
                        require(pair==whole(),"mirror")
                        states.append(pair)
                a1 = a.read(1)
                early = a.read(3)
                apply(gaps[0])
                b1 = b.read(5)
                common = whole()
                t1 = len(states)
                apply(gaps[1])
                a2 = a.read(7)
                t2 = len(states)
                apply(gaps[2])
                b2 = b.read(9)
                t3 = len(states)
                apply(gaps[3])
                delivery = whole()
                pair = bits(a1,b1)
                decision = decide([a1,b1,a2])
                good = decision["state"]=="coexisted"
                require(not good or tuple(map(int,decision["pair"]))==pair,"reported pair")
                double = same(a1,a2) and same(b1,b2)
                require(good==("A" not in gaps[0]+gaps[1]),"schedule oracle A")
                require(double==(good and "B" not in gaps[1]+gaps[2]),"schedule oracle B")
                if good and not double:
                    gains+=1
                rules = {"common":(True,t1),"AB":(True,t1),"AAB":(same(a1,early),t1),
                         "ABA_value":(a1["value"]==a2["value"],t2),
                         "ABA_revision":(good,t2),"ABAB_revision":(double,t3)}
                for key,(accept,cut) in rules.items():
                    choice = common if key=="common" else pair
                    exists = choice in states[:cut]
                    s=stats[key]
                    s["accepted"]+=accept
                    s["abstained"]+=not accept
                    s["missed_existing"]+=not accept and exists
                    s["never_coexisted"]+=accept and not exists
                    s["wrong_at_B"]+=accept and choice!=common
                    s["changed_by_delivery"]+=accept and choice!=delivery
                if gaps in (["AB","BA","",""],["B","","",""],["","","","B"],["","","B",""]):
                    witnesses["|".join(gaps)] = dict(values=[a1["value"],b1["value"],a2["value"]],
                        states=states,at_B=common,at_delivery=delivery,decision=decision["state"],double=double)
    finally:
        mirror.close()
    require(cases==769 and gains>0 and len(witnesses)==4,"coverage")
    require(stats["ABA_value"]["never_coexisted"]>0,"value control")
    for k in ("common","ABA_revision","ABAB_revision"):
        require(stats[k]["wrong_at_B"]==stats[k]["never_coexisted"]==0,k)
    require(stats["ABA_revision"]["changed_by_delivery"]>0,"freshness")
    return dict(cases=cases,metrics=stats,three_only=gains,witnesses=witnesses)

def controls():
    # Both outer reads return value zero, revision zero, in different lifetimes.
    with worker("B") as b:
        with worker("A","first") as a:
            first = a.read(1)
            a.call("flip")
            b.call("flip")
            middle = b.read(3)
            b.call("flip")
        with worker("A","second") as replacement:
            last = replacement.read(5)
            require(first["revision"]==last["revision"]==0,"restart numbers")
            restarted = decide([first,middle,last])
            require(restarted.get("reason")=="epoch","restart")
            hidden = decide([first,middle,dict(last,epoch="first")])
            require(hidden["state"]=="coexisted","hidden restart control")
            # Replay B's earlier reply while the current pair is (0,0).
            now = replacement.read(7)
            require(b.audit()[0]==0 and middle["value"]=="1","cache value")
            stale = dict(middle,start=9,finish=10,linearizable=False)
            again = replacement.read(11)
            refused = decide([now,stale,again])
            require(refused.get("reason")=="contract","cache contract")
            lie = decide([now,dict(stale,linearizable=True),again])
            require(lie["state"]=="coexisted","hidden cache control")
            live = b.read(13)
            end = replacement.read(15)
            require(decide([again,live,end])["state"]=="coexisted","quiet")
    cases = [
        ([again,dict(live,start=12),end],"order"),
        ([again,live,dict(end,source="C")],"sources"),
        ([again,live,dict(end,advances=False)],"contract"),
        ([again,live,dict(end,value="1")],"conflict"),
        ([again,live,dict(end,revision=5)],"revision"),
        ([again,live,dict(end,revision=True)],"invalid"),
        ([again,live,dict(end,epoch="")],"invalid"),
        ([again,live,dict(end,linearizable=1)],"invalid"),
        ([again,live,dict(end,start=16)],"invalid"),
        ([again,live,dict(end,extra=None)],"invalid"),
        ([again,live],"invalid"),
    ]
    for rows,expected in cases:
        result = decide(rows)
        require(result.get("reason",result["state"])==expected,"case "+expected)
    raw = json.dumps([again,live,end]).encode()
    for item in (b"\xff",b"["*1500,raw.replace(b'"revision":',b'"revision":0,"revision":',1),b" "*65537):
        require(module.decode(item)=={"state":"invalid"},"decode")
    return dict(restart=restarted,declared_cache=refused,hidden_epoch_reuse=hidden,
                hidden_stale_cache=lie,other_controls=len(cases)+4)

if __name__ == "__main__":
    start = time.perf_counter()
    report = grid()
    report["controls"] = controls()
    print(json.dumps(report,indent=2,sort_keys=True))
    print("Elapsed wall seconds, including setup and checks: %.3f" % (time.perf_counter()-start),
          file=sys.stderr)
