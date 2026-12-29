"""Capacity, decision and contention experiments. All inputs are synthetic."""
import csv
import io
import itertools
import json
import sqlite3
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from itertools import product
from pathlib import Path
from threading import Barrier


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def contention():
    init = "create table ledger(batch integer, token text primary key, active integer not null)"
    guarded = """insert into ledger select ?,?,1 where not exists
                 (select 1 from ledger where batch=? and active=1)"""
    retire = "update ledger set active=0 where batch=? and active=1 and token=?"
    results = {}
    with tempfile.TemporaryDirectory() as d, ThreadPoolExecutor(max_workers=2) as pool:
        path = Path(d) / "ledger.db"

        def connection():
            return closing(sqlite3.connect(path, isolation_level=None, timeout=10))

        with connection() as db:
            db.execute(init)

        def attempt(batch, name, gate, atomic):
            with connection() as db:
                seen = db.execute("select count(*) from ledger where batch=? and active=1", (batch,)).fetchone()[0]
                gate.wait(12)
                check(seen == 0, "initial snapshot")
                token = f"{batch}-{name}"
                if atomic:
                    return db.execute(guarded, (batch, token, batch)).rowcount
                return db.execute("insert into ledger values(?,?,1)", (batch, token)).rowcount

        for atomic in (False, True):
            rows = []
            for i in range(32):
                batch = 32*int(atomic) + i
                gate = Barrier(2)
                jobs = [pool.submit(attempt, batch, a, gate, atomic) for a in ("x", "y")]
                issued = sum(j.result() for j in jobs)
                with connection() as db:
                    grants = db.execute("select token from ledger where batch=? and active=1", (batch,)).fetchall()
                    check(issued == len(grants) == (1 if atomic else 2), "ledger")
                    row = dict(batch=batch, granted=issued, active=len(grants))
                    if atomic:
                        old, new = grants[0][0], f"{batch}-next"
                        changes = [
                            db.execute(guarded, (batch, new, batch)).rowcount,
                            db.execute(retire, (batch, "unknown")).rowcount,
                            db.execute(retire, (batch, old)).rowcount,
                            db.execute(retire, (batch, old)).rowcount,
                            db.execute(guarded, (batch, new, batch)).rowcount,
                            db.execute(retire, (batch, old)).rowcount]
                        check(changes == [0, 0, 1, 0, 1, 0], "release")
                        check(db.execute("select token from ledger where batch=? and active=1",
                                           (batch,)).fetchall() == [(new,)], "late event")
                        row["release_changes"] = changes
                    rows.append(row)
            results["conditional" if atomic else "split_read_write"] = rows
    return results


TICKS = range(-1, 212)
WINDOW = ("shop_A", "cart_1", "line_1", "hold_1", "stock_1", 3)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def can_open(profile, server_time, observed, current=WINDOW, deadline=0):
    """Assume one unit and a complete, current, typed context with no other writes.
    Revision is the local generation of the hold, not a vendor event version.
    """
    if current is None or observed is None:
        return False
    ident, state = observed
    if ident != current:
        return False
    if profile == "predicate" and state == "live_read":
        return server_time is not None and server_time >= deadline
    if profile == "deferred":
        return state in ("Expired", "Released")
    return False


def witness():
    samples = []
    for state in ["Created", "Updated", "Expired", "Released", "Committed", "unknown",
                  "warning_quantity_unchanged", "release_requested"]:
        samples.append((state, "deferred", 10, (WINDOW,state), WINDOW,0,
                        state in ("Released","Expired")))
    for i, label in enumerate(("seller","cart","line","hold","stock","generation")):
        stale = list(WINDOW)
        stale[i] = 2 if i == 5 else "other"
        samples.append((label,"deferred",10,(tuple(stale),"Released"),WINDOW,0,False))
    samples += [
        ("lost","deferred",99,None,WINDOW,0,False),
        ("uncertain_after_partial_update","deferred",99,(WINDOW,"Expired"),None,0,False),
        ("past_snapshot","predicate",0,(WINDOW,"cached"),WINDOW,0,False),
        ("clock_missing","predicate",None,(WINDOW,"live_read"),WINDOW,0,False),
        ("early_clock","predicate",-1,(WINDOW,"live_read"),WINDOW,0,False),
        ("extended","predicate",1,(WINDOW,"live_read"),WINDOW,30,False),
        ("equal","predicate",0,(WINDOW,"live_read"),WINDOW,0,True),
        ("unknown_profile","other",0,(WINDOW,"Expired"),WINDOW,0,False),
    ]
    rows = []
    for name, mode, t, obs, current, end, expected in samples:
        answer = can_open(mode,t,obs,current,end)
        require(answer == expected,name)
        rows.append(dict(test=name,expected=expected,actual=answer))
    return rows


def timelines(db):
    # A new decision is evaluated at each tick, never actually executed.
    worlds = [("predicate",0,0)] + [("deferred",d,r) for d,r in
                                             product((0,1,10,60,180),(0,2,30))]
    db.execute("create table w(id integer primary key, kind text, released int, lag int)")
    db.executemany("insert into w(kind,released,lag) values(?,?,?)",worlds)
    db.execute("create table tick(t int)")
    db.executemany("insert into tick values(?)", [(t,) for t in TICKS])
    # Oracle and conservative comparator use the upstream semantics only at
    # their respective abstract observation boundaries. No vendor is timed.
    sql = db.execute("""
        select w.id,t,case when kind='predicate' then 0>t else t<released end,
               case when kind='predicate' then not(0>t) else t>=released+lag end
        from w cross join tick order by w.id,t
    """).fetchall()
    stream = io.StringIO(newline="")
    writer = csv.writer(stream,lineterminator="\n")
    labels = ("deadline","wait60","profile","client_fast1")
    writer.writerow(["world","regime","delay_s","receipt_lag_s","server_t","held",
                     "observed",*labels])
    summ = []
    for index, (kind, delay, lag) in enumerate(worlds,1):
        first = {}
        for t in TICKS:
            ident,at,held,classic = sql[(index-1)*len(TICKS)+t-TICKS.start]
            require((ident,at) == (index,t), "order")
            require(bool(held) == (t < delay), "oracle")
            state = "live_read" if kind == "predicate" else (
                "Expired" if t-delay >= lag else "Created")
            profile = can_open(kind,t,(WINDOW,state))
            require(profile == bool(classic), "different decisions")
            decisions = (t>=0,t>=60,profile,t+1>=0)
            writer.writerow([index,kind,delay,lag,t,held,state,*map(int,decisions)])
            for name,allow in zip(labels,decisions,strict=True):
                if allow:
                    first.setdefault(name,t)
                require(allow == (name in first), "time reversal")
        require(first["profile"] == delay+lag, "premature or avoidably late")
        summ.append(dict(world=index,profile=kind,release_s=delay,lag_s=lag,first_s=first))
    totals = {}
    for name in labels:
        differences = [row["first_s"][name]-row["release_s"] for row in summ[1:]]
        totals[name] = dict(n=len(differences),premature=sum(v<0 for v in differences),
            late=sum(v>0 for v in differences),on_release=differences.count(0),
            overlap_seconds=sum(max(-v,0) for v in differences),
            wait_seconds=sum(max(v,0) for v in differences))
    require(len(sql)==3408 and totals["profile"]["premature"]==0,"scope")
    # Equality at one frozen time. A row can exist but not be counted.
    eq = db.execute("select 0>0 as counted, 0<0 as removable").fetchone()
    require(eq==(0,0),"equality")
    return stream.getvalue(),dict(ticks=len(sql),deferred_totals=totals,
        worlds=summ,controls=witness(),predicate_equal=dict(counted=eq[0],removable=eq[1]))


A = {
    "eligibility_failure_only": [0,1],
    "release_requested": [0,1],
    "release_receipt_for_other_session": [0,1],
    "matched_release_confirmed": [0],
    "contract_excludes_hold": [0],
    "completion_unresolved": None,
}
B = {"nonholding_quote": [0], "holding_session": [1], "unspecified_one_unit_max": [0,1]}
OFFERS = {"public_140_nonrefundable": "reassess_no_inherited_flexibility",
          "other_150_flexible": "reassess_even_at_same_price"}



def classify(a, b):
    if a == "completion_unresolved":
        return False
    return (a in ("matched_release_confirmed", "contract_excludes_hold")
            or b == "nonholding_quote")


def alternatives():
    rows = []
    for i, (a, b, offer) in enumerate(itertools.product(A, B, OFFERS)):
        peaks = sorted(set(x+y for x,y in itertools.product(A[a] or [], B[b])))
        permitted = bool(peaks) and max(peaks) <= 1
        decision = classify(a, b)
        if decision != permitted:
            raise ValueError((a, b, offer))
        rows.append(dict(id=f"F01-{i+1:02d}", observation_A=a, action_B=b, alternative=offer,
                         peak_possibilities=peaks, consult_B=decision,
                         next_if_offered=OFFERS[offer] if permitted else "wait",
                         may_finalize=False, may_reuse_consent=False,
                         naive=a != "completion_unresolved",
                         wait_for_clear_A=A[a] == [0]))
    return rows


def budget(bounds, limit):
    selected = []
    for i, bound in enumerate(bounds):
        if bound <= limit:
            selected.append(i)
            limit -= bound
    return selected


def uncertain():
    grid = []
    for world in itertools.product(range(3), repeat=6):
        # 0: declared and actual zero, 1: possible but zero, 2: possible and one
        bounds = [int(x > 0) for x in world]
        actual = [int(x == 2) for x in world]
        picks = budget(bounds, 1)
        peak = sum(actual[i] for i in picks)
        oracle = 6 - max(0, sum(actual)-1)
        check(peak <= 1 and len(picks) == 6 - max(0, sum(bounds)-1), "ceiling")
        grid.append(["".join(map(str, world)), len(picks), peak, oracle, oracle-len(picks)])
    return {"count": len(grid), "gap_positive": sum(x[4] > 0 for x in grid),
            "mean": sum(x[1] for x in grid)/len(grid),
            "no_gain_over_one": sum(x[1] == 1 for x in grid),
            "max_gap": max(x[4] for x in grid),
            "all_prudent_no_effect": next(x for x in grid if x[0] == "111111"),
            "columns": ["world", "opened", "peak", "hindsight_optimum", "missed"],
            "rows": grid}


def bound(offer, binding, now):
    """Synthetic, one unit per offer. Only an explicit matched promise grants zero."""
    if binding is None:
        return 1
    start, end = binding.get("from"), binding.get("to")
    valid = (type(start) is int and type(end) is int and start <= now < end)
    return int(not (valid and all(binding.get(k) == offer[k] for k in
                                 ["seller", "id", "rev", "operation"])
                   and binding.get("capacity") == "none"))


def time_cases():
    offer = dict(seller="A", id="1", rev="r2", operation="create_booking")
    promise = {**offer, "capacity":"none", "from":2, "to":7}
    cases = {"valid": (offer, promise, 2), "before": (offer, promise, 1),
             "at_end": (offer, promise, 7), "after": (offer, promise, 9),
             "missing": (offer, None, 2), "invalid": (offer, {**promise,"to":1}, 2),
             "old_version": ({**offer,"rev":"r3"}, promise, 2),
             "other_seller": ({**offer,"seller":"B"}, promise, 2),
             "other_offer": ({**offer,"id":"2"}, promise, 2),
             "other_operation": ({**offer,"operation":"update_booking"}, promise, 2),
             "holdable_only": (offer, {**offer, "from":2, "to":7, "holdable":True}, 2)}
    costs = {k: bound(*x) for k,x in cases.items()}
    check(costs == {k:int(k != "valid") for k in cases}, "match")
    # One allowance already spent. At planning time the offer fit, at dispatch it no longer fits.
    check(budget([bound(offer, promise, 6)], 0) == [0], "plan")
    check(budget([bound(offer, promise, 7)], 0) == [], "recheck")
    # Assume the supplier will take one in violation of its valid promise.
    # Forced precondition rejects before the effect in the proposed server model.
    observed = 1
    peak_unchecked = 1 + observed
    peak_checked = 1 + (observed if observed <= costs["valid"] else 0)
    check((peak_unchecked, peak_checked) == (2, 1), "condition")
    return dict(bounds=costs, planned_at_6=True, permitted_at_7=False,
                false_promise_peak=peak_unchecked, enforced_peak=peak_checked)


def direct(mapping, m):
    if m.get("localDone") is not True or any(m.get(k) != mapping[k] for k in
                                             ("mission","robot","orderId","orderUpdateId")):
        return "UNKNOWN"
    if not m.get("lastNodeId") or m.get("lastNodeSequenceId") is None:
        return "UNKNOWN"
    return ("ARRIVAL" if (m["lastNodeId"],m["lastNodeSequenceId"]) ==
            (mapping["dest"],mapping["seq"]) else "OTHER")


def sql(db, m):
    row = db.execute("""select case
            when :lastNodeId is null or :lastNodeId='' or :lastNodeSequenceId is null then 'UNKNOWN'
            when dest=:lastNodeId and seq=:lastNodeSequenceId then 'ARRIVAL' else 'OTHER' end
            from map where :localDone=1 and mission=:mission and robot=:robot
              and ord=:orderId and rev=:orderUpdateId""", m).fetchone()
    return row[0] if row else "UNKNOWN"


def cross(db):
    db.execute("create table map(mission text primary key,robot text,ord text,rev int,dest text,seq int)")
    out = []
    for i, row in enumerate(initial_robots()):
        n = i // 3
        expected = row["expected"]
        mapping = dict(mission=f"m{n}",robot=f"r{n}",orderId=f"o{n}",orderUpdateId=1,
                       dest=row["destination"],seq=row["seq"])
        db.execute("delete from map")
        db.execute("insert into map values (:mission,:robot,:orderId,:orderUpdateId,:dest,:seq)",mapping)
        cases = [("source", {}, expected), ("identity", {"robot":"other"}, "UNKNOWN"),
                 ("not_done", {"localDone":False}, "UNKNOWN")]
        if expected == "ARRIVAL":
            cases += [("mission", {"mission":"different"}, "UNKNOWN"), ("order", {"orderId":"other"}, "UNKNOWN"),
                      ("revision", {"orderUpdateId":2}, "UNKNOWN"), ("missing_node", {"lastNodeId":""}, "UNKNOWN"),
                      ("node", {"lastNodeId":"Z"}, "OTHER"), ("seq", {"lastNodeSequenceId":0}, "OTHER"),
                      ("missing_seq", {"lastNodeSequenceId":None}, "UNKNOWN")]
        for label, change, target in cases:
            msg = {**row["event"],**change}
            a, b = direct(mapping,msg), sql(db,msg)
            check(a == b == target, (i, label, a,b,target))
            out.append([i,label,target,a,b])
    check(len(out) == 256, "case count")
    return {"columns":["original_index","change","expected","direct","sql"],
            "rows":out,"arrival_count":sum(x[3]=="ARRIVAL" for x in out)}


def initial_robots():
    for i, expected in product(range(16), ("ARRIVAL", "OTHER", "UNKNOWN")):
        seq = 2*i+2
        msg = dict(mission=f"m{i}", robot=f"r{i}", orderId=f"o{i}", orderUpdateId=1,
                   lastNodeId="P", lastNodeSequenceId=seq, localDone=True)
        if expected == "UNKNOWN":
            key,value = (("orderUpdateId",0), ("orderId","other"), ("lastNodeId",""),
                         ("lastNodeSequenceId",None))[i % 4]
            msg[key] = value
        yield dict(event=msg,destination="X" if expected=="OTHER" else "P",seq=seq,expected=expected)


def limit_check():
    def exhaustive(costs):
        return max(sum(mask) for mask in product((0,1),repeat=6)
                   if sum(c*s for c,s in zip(costs,mask,strict=True))<=1)
    total = 0
    unsafe = 0
    for costs in product((0,1),repeat=6):
        chosen = budget(costs,1)
        check(len(chosen) == exhaustive(costs) and sum(costs[i] for i in chosen)<=1, "perfect")
        unsafe += int(sum(costs)>1)
        total += len(chosen)
    partial = uncertain()
    for digits,opened,peak,optimum,missed in partial.pop("rows"):
        check(exhaustive([int(k!="0") for k in digits])==opened, "declared")
        check(exhaustive([int(k=="2") for k in digits])==optimum, "oracle")
    partial.pop("columns")
    checks = time_cases()
    ledger = contention()
    return dict(perfect=dict(worlds=64,all_unsafe=unsafe,blind_quotes_per_world=1,
                             quote_count=total,mean=total/64),
                uncertain=partial, seller_controls=checks,
                two_workers_32_pairs={k:sum(r["granted"] for r in v) for k,v in ledger.items()})


def switches():
    cases = alternatives()
    check(len(cases)==36 and all(not r["may_finalize"] and not r["may_reuse_consent"]
                                 for r in cases), "consent")
    counts = {}
    for key in ("naive","wait_for_clear_A","consult_B"):
        counts[key] = dict(consult=sum(r[key] for r in cases),
                           at_risk=sum(r[key] and 2 in r["peak_possibilities"] for r in cases),
                           excess_wait=sum(not r[key] and r["consult_B"] for r in cases))
    before = ("same-id", 150, "flexible")
    offers = [("same-id",p,terms) for p,terms in product((140,150),("flexible","final"))]
    unsafe = [item for item in offers if item[1]==before[1] and item!=before]
    check(len(unsafe)==1 and counts["consult_B"]["at_risk"]==0, "changed terms")
    return dict(capacity_vectors=36, scoped_counts=counts,
                unresolved_finalizations=sum(not r["peak_possibilities"] for r in cases),
                terms_vectors=4, changed=sum(v!=before for v in offers), missed_by_price=len(unsafe))


def occupancy(db):
    stream,timing = timelines(db)
    reader = csv.DictReader(io.StringIO(stream))
    check(len(reader.fieldnames)==len(set(reader.fieldnames)),"columns")
    ticks = [r for r in reader if r["regime"]=="deferred"]
    for key,metric in timing["deferred_totals"].items():
        check(sum(row["held"]==row[key]=="1" for row in ticks)==metric["overlap_seconds"],key)
        check(sum(row["held"]==row[key]=="0" for row in ticks)==metric["wait_seconds"],key)
    # A grouping alone cannot establish conversion. Here the outcomes are given.
    def wasted(outcomes):
        if any(status is None for status in outcomes):
            return None
        return sum(5 for converted in outcomes if not converted)
    return dict(held_minutes=30,
                unconverted_minutes=dict(one_purchase=wasted([True]+[False]*5),
                                         six_purchases=wasted([True]*6),
                                         unresolved=wasted([True]*5+[None])),
                deferred=timing["deferred_totals"],timeline_rows=timing["ticks"],
                scope_controls=len(timing["controls"]),expiry_boundary=timing["predicate_equal"])


def queue():
    # Three unit slots. Each request, if selected, grants one different slot.
    def analyze(labels):
        def lost(order, keyed):
            candidates = [labels[i] for i in order]
            if keyed:
                candidates=list(dict.fromkeys(candidates))
            return min(3,len(set(labels))) - len(set(candidates[:3]))
        trials = list(itertools.permutations(range(5)))
        keyed = [lost(p,True) for p in trials]
        random_order = [lost(p,False) for p in trials]
        check(not any(keyed) and len(trials)==120,"queue")
        return dict(fifo_unserved=lost(range(5),False),permutations=len(trials),
                    random_unserved_sum=sum(random_order),
                    random_orders_losing_service=sum(k>0 for k in random_order),
                    distinct_first_unserved=sum(keyed))
    repeated = analyze("AAABC")
    separate = analyze("ABCDE")
    check(repeated["fifo_unserved"]==2 and separate["random_unserved_sum"]==0, "control")
    return dict(one_repeated=repeated, distinct=separate)


def main():
    with closing(sqlite3.connect(":memory:")) as db:
        robots=cross(db)
        result={"01":limit_check(),"06":switches(),"07":occupancy(db),
                "10":{"logical":dict(Counter(r[3] for r in robots["rows"])),
                      "matched_sql":len(robots["rows"])},"18":queue()}
    return result


if __name__ == "__main__":
    print(json.dumps(main(),sort_keys=True))
