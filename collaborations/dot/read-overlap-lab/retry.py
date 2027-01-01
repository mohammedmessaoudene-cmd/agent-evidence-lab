"""Separate objective: allow a replacement pair at the third read."""
from itertools import product
from pathlib import Path
import importlib.util
import json
import time
import sys

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("two_source_lab", HERE/"lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
require = lab.require

def five():
    # Enumerate gap lengths first, independently of lab.schedule().
    for n in range(6):
        for m in range(6-n):
            for k in range(6-n-m):
                for w in product("AB",repeat=5):
                    s="".join(w)
                    yield [s[:n],s[n:n+m],s[n+m:n+m+k],s[n+m+k:]]

def run(cases, expected):
    count=reads=three=four=different=lost=0
    example=None
    with lab.worker("A") as a, lab.worker("B") as b:
        def apply(gap):
            for key in gap:
                (a if key=="A" else b).call("flip")
        def observe():
            return [str(a.audit()[0]),str(b.audit()[0])]
        for gaps in cases:
            count+=1
            a.call("clear")
            b.call("clear")
            a1=a.read(1)
            apply(gaps[0])
            b1=b.read(3)
            at_b=observe()
            apply(gaps[1])
            a2=a.read(5)
            at_a=observe()
            result=lab.decide([a1,b1,a2])
            reads+=3
            initial=[a1["value"],b1["value"]]
            pair=None
            apply(gaps[2])
            if result["state"]=="coexisted":
                three+=1
                pair=result["pair"]
                require(pair==at_b==initial,"first certificate")
            else:
                require(result=={"state":"unknown","reason":"revision"},"unexpected failure")
                b2=b.read(7)
                reads+=1
                second=lab.decide([b1,a2,b2])
                require(lab.decide([dict(b1,advances=False),a2,b2]).get("reason")=="contract",
                        "missing revision guarantee")
                if second["state"]=="coexisted":
                    four+=1
                    pair=second["pair"][::-1]  # return A, B
                    require(pair==at_a,"replacement certificate")
                    different+=initial!=pair
                    if pair!=initial and example is None:
                        example=dict(gaps=gaps,initial=initial,replacement=pair,at="A2")
            apply(gaps[3])
            if pair is not None:
                lost+=pair!=observe()
            # Schedule-only oracle for both decisions, independent of returned labels.
            first_valid="A" not in gaps[0]+gaps[1]
            second_valid="B" not in gaps[1]+gaps[2]
            require(first_valid==(result["state"]=="coexisted"),"A stability")
            require((pair is not None)==(first_valid or second_valid),"B stability")
    require(count==expected and reads==4*count-three and four>0 and different>0,"coverage")
    return dict(cases=count,reads=reads,at_B1=three,at_A2=four,changed_from_initial=different,
                unknown=count-three-four,different_at_delivery=lost,example=example)

if __name__=="__main__":
    t=time.perf_counter()
    results={"zero_to_four":run(lab.schedule(),769),"five":run(five(),1792)}
    print(json.dumps(results,indent=2,sort_keys=True))
    print("Elapsed wall seconds, including controls: %.3f"%(time.perf_counter()-t),file=sys.stderr)
