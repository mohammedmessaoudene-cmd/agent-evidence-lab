"""Run all offline experiments from this directory and compare with recorded results."""
import json
from pathlib import Path
import subprocess
import sys
D=Path(__file__).resolve().parent

def run(program, data=b""):
    result=subprocess.run([sys.executable,"-I","-B","-S","-X","utf8",program],
                          input=data,cwd=D,capture_output=True,timeout=180)
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf-8",errors="replace")[-1800:])
    return result.stdout

def verify():
    reply=run("overlap.py",(D/"examples.jsonl").read_bytes())
    if reply.splitlines()!=(D/"answers.jsonl").read_bytes().splitlines():
        raise RuntimeError("example output")
    main=json.loads(run("lab.py"))
    follow=json.loads(run("retry.py"))
    if main!=json.loads((D/"expected.json").read_bytes()):
        raise RuntimeError("main experiment")
    if follow!=json.loads((D/"retry-results.json").read_bytes()):
        raise RuntimeError("replacement experiment")
    return dict(main=main,replacement=follow,examples=len(reply.splitlines()))

if __name__=="__main__":
    print(json.dumps(verify(),indent=2,sort_keys=True))
