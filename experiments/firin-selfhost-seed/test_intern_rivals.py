"""No performance credit without the fastest of five independent references.
Scope: admitted long-identifier token streams, whole process wall time only.
Separate diagnostic suite; never changes V117 frozen acceptance.
"""
import json,os,pathlib,random,subprocess,sys,tempfile,time
from test_bootstrap_slices import run
from test_bootstrap_bundle_regression import stats
from test_bootstrap_hash_intern import frame,longname,bucket,oracle
ROOT=pathlib.Path(__file__).parent
RIVALS=("gcc","clang","g++","clang++","rustc")
def main():
    bundle=pathlib.Path(sys.argv[1]).resolve()
    rng=random.Random(0x5B1259)
    subprocess.run(["sha256sum","--strict","--check","--status","SHA256SUMS"],cwd=bundle,check=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);paths={k:t/k for k in ("firin",*RIVALS)}
        if len(sys.argv)>=3:
            paths["firin"]=pathlib.Path(sys.argv[2]).resolve()
        else:
            subprocess.run(["/bin/bash",bundle/"sutlac-bootstrap.sh",bundle,ROOT/"lexer_bootstrap_adaptive_intern.stc",paths["firin"]],check=True,timeout=65)
        if len(sys.argv)==4:
            paths["parent"]=pathlib.Path(sys.argv[3]).resolve()
        versions={}
        for k in RIVALS:
            versions[k]=subprocess.check_output([k,"--version"],text=True).splitlines()[0]
            if k=="rustc":
                cmd=[k,"--edition=2021","-C","opt-level=3","-C","target-cpu=native",ROOT/"intern_reference.rs","-o",paths[k]]
            else:
                cpp="++" in k
                cmd=[k,"-O3","-march=native","-Wall","-Wextra","-Werror","-x","c++" if cpp else "c","-std=c++20" if cpp else "-std=c17",ROOT/"intern_reference.c","-o",paths[k]]
            # Preserve native ISA and strict source diagnostics. On hosts
            # where Clang's native feature discovery reports the documented
            # AVX10.1-256 promotion warning as an error, retry only that
            # diagnostic as a warning. Never skip a rival or reduce its ISA.
            completed=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
            print("INTERN_RIVAL_BUILD",json.dumps({"rival":k,"argv":[str(x) for x in cmd],"returncode":completed.returncode,"stdout":completed.stdout,"stderr":completed.stderr}),flush=True)
            if completed.returncode and k in ("clang","clang++"):
                errors=[line for line in completed.stderr.splitlines() if "error:" in line]
                if errors and all("invalid feature combination" in line and "avx10.1-256" in line and "avx10.1-512" in line and "-Winvalid-feature-combination" in line for line in errors):
                    cmd=[cmd[0],"-Wno-error=invalid-feature-combination",*cmd[1:]]
                    completed=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
                    print("INTERN_RIVAL_BUILD_RETRY",json.dumps({"rival":k,"argv":[str(x) for x in cmd],"returncode":completed.returncode,"stdout":completed.stdout,"stderr":completed.stderr}),flush=True)
            completed.check_returncode()
        print("INTERN_RIVAL_VERSIONS",json.dumps(versions),flush=True)
        unique=[longname(i) for i in range(2049)]
        fixtures={str(n):unique[:n] for n in (0,1,8,31,32,33,128,512,1024,2048)}
        fixtures["repeat"]=unique[:1024]+unique[:1024][::-1]
        collisions=[]
        for i in range(1500000):
            name=longname(i)
            if bucket(name)==4095:collisions.append(name)
            if len(collisions)==48:break
        assert len(collisions)==48
        fixtures["collision"]=collisions+collisions[::-1]
        fixtures["mixed"]=[unique[rng.randrange(512)] for _ in range(2048)]
        for n in (2048,2049):
            names=unique[:n]
            data=frame(b" ".join(names)+b" ");want=oracle(names)
            for k in paths:assert run(paths[k],data)==want,(k,n)
        wins=five=parentwins=0
        cpu=next((l.split(":",1)[1].strip() for l in pathlib.Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),"unknown")
        for label,names in fixtures.items():
            data=frame(b" ".join(names)+(b" " if names else b""));want=oracle(names)
            samples={k:[] for k in paths}
            for i in range(36):
                order=list(paths);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();actual=run(paths[k],data);elapsed=time.perf_counter_ns()-start
                    assert actual==want,(label,k)
                    if i>=5:samples[k].append(elapsed)
            result={k:stats(v) for k,v in samples.items()}
            best=min(RIVALS,key=lambda k:result[k]["median_ns"])
            a=result["firin"]["median_ns"];b=result[best]["median_ns"]
            win=a<b;gate=5*a<=b;wins+=win;five+=gate
            if "parent" in result:
                p=result["parent"]["median_ns"];parentwins+=p<b
                print("INTERN_PAIRED_DIAGNOSTIC",json.dumps({"fixture":label,"cpu":cpu,"parent_ns":p,"candidate_ns":a,"best_ns":b,"parent_ratio":b/p,"candidate_ratio":b/a,"new_lead":win and p>=b,"lost_lead":p<b and not win,"parent_win":p<b,"candidate_win":win,"parent_p95_ns":result["parent"]["p95_ns"],"candidate_p95_ns":result["firin"]["p95_ns"],"parent_p99_ns":result["parent"]["p99_ns"],"candidate_p99_ns":result["firin"]["p99_ns"]},sort_keys=True),flush=True)
            print("INTERN_RIVAL_SCORE",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),"cpu":cpu,"cc":os.environ.get("CC","unknown"),"fixture":label,"names":len(names),"best_rival":best,"firin_ns":a,"best_ns":b,"ratio":b/a,"win":win,"fivefold":gate,"runtime":result,"frozen_acceptance":False},sort_keys=True),flush=True)
        if "parent" in paths:
            print("INTERN_PAIRED_SUMMARY",json.dumps({"parent_wins":parentwins,"candidate_wins":wins,"total":len(fixtures),"includes_empty":True}),flush=True)
        print("INTERN_RIVAL_SUMMARY",json.dumps({"wins":wins,"fivefold":five,"total":len(fixtures),"scope":"long-identifier process","frozen_acceptance":False}),flush=True)
if __name__=="__main__":main()
