"""Native typed-stack and checked-range gates; diagnostic timings are not 5x acceptance."""
import argparse
import json
import math
import os
import pathlib
import platform
import random
import statistics
import subprocess
import tempfile
import time
from test_bootstrap_slices import MAX, pack, run

ROOT = pathlib.Path(__file__).parent

def oracle(code):
    if not 1 <= len(code) <= 4096:
        return 65, b""
    stack = []
    peak = 0
    for i, (op, arg) in enumerate(code):
        if op == 1:
            stack.append("u64")
        elif op == 2 and arg in (0, 1):
            stack.append("bool")
        elif arg == 0 and op in (3, 4) and stack[-2:] == ["u64", "u64"]:
            stack[-2:] = ["u64" if op == 3 else "bool"]
        elif arg == 0 and op == 5 and stack:
            stack.pop()
        elif arg == 0 and op in (6, 7) and i == len(code) - 1:
            if stack == ["u64" if op == 6 else "bool"]:
                return 0, pack(peak)
            return 65, b""
        else:
            return 65, b""
        peak = max(peak, len(stack))
    return 65, b""

def payload(code):
    return pack(len(code), *(word for pair in code for word in pair))

def timings(samples):
    ordered = sorted(samples)
    median = statistics.median(ordered)
    return {"raw_ns": samples, "median_ns": median,
            "p95_ns": ordered[math.ceil(len(ordered)*.95)-1],
            "p99_ns": ordered[math.ceil(len(ordered)*.99)-1],
            "mad_ns": statistics.median(abs(x-median) for x in ordered)}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("firin", type=pathlib.Path)
    a = p.parse_args()
    rng = random.Random(0xB10)
    long_code = [(1, i) for i in range(2048)] + [(3, 0)] * 2047 + [(6, 0)]
    codes = [[], [(1,0),(6,0)], [(2,1),(7,0)], [(2,2),(7,0)],
             [(1,MAX),(1,1),(4,0),(7,0)], [(5,0)], [(3,0)],
             [(1,0),(6,0),(1,1)], [(1,1),(7,0)], [(2,0),(6,0)],
             [(1,0),(1,1),(6,0)], [(1,0),(5,1)], [(1,0),(6,1)],
             [(8,0)], long_code, [(1,0)] * 4096, [(1,0)] * 4097]
    for _ in range(120):
        count = rng.randrange(2, 30)
        code = [(1,rng.getrandbits(64)) for _ in range(count)]
        code += [(3,0)] * (count-2) + [(4,0),(7,0)]
        codes.append(code)
        j = rng.randrange(len(code))
        changed = code.copy()
        changed[j] = (rng.randrange(0,10), rng.randrange(0,3))
        codes.append(changed)
    for _ in range(160):
        codes.append([(rng.randrange(0,10),rng.randrange(0,3)) for _ in range(rng.randrange(0,25))])
    ranges = [(0,0,0), (MAX,0,MAX), (MAX,1,MAX), (MAX-1,1,MAX),
              (MAX-1,2,MAX), (1,0,0), (0,MAX,MAX), (1,MAX,MAX)]
    for _ in range(320):
        cap = rng.getrandbits(64)
        off = rng.randrange(cap+1)
        length = rng.choice([cap-off, max(0,cap-off-1), min(MAX,cap-off+1),rng.getrandbits(64)])
        ranges.append((off,length,cap))
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        t = pathlib.Path(tmp)
        for mode, flags in [("scalar",["--no-opt"]),("optimized",[]),("adaptive",["--auto-v109"])]:
            ir, ck = t/(mode+"_ir"), t/(mode+"_range")
            for name, exe in [("verify_typed_stack",ir),("checked_range",ck)]:
                subprocess.run([a.firin.resolve(),ROOT/(name+".stc"),"-o",exe,*flags],check=True,timeout=120)
            for code in codes:
                assert run(ir,payload(code)) == oracle(code), (mode,code[:16])
            for raw in [b"",pack(1),pack(1,1)]:
                assert run(ir,raw) == (74,b"")
            for off,length,cap in ranges:
                assert run(ck,pack(off,length,cap)) == (0,pack(int(off+length<=cap))), (off,length,cap)
            print("TYPED_STACK",mode,len(codes)+3,"CHECKED_RANGE",len(ranges),"PASS",flush=True)
            results[mode] = (ir,flags)
        raw = payload(long_code)
        want = oracle(long_code)
        samples = {mode: [] for mode in results}
        compile_samples = {mode: [] for mode in results}
        # Interleave order to reduce drift. No clock overhead subtraction.
        for i in range(21):
            order = list(results)
            rng.shuffle(order)
            for mode in order:
                exe, flags = results[mode]
                start = time.perf_counter_ns()
                got = run(exe,raw)
                samples[mode].append(time.perf_counter_ns()-start)
                assert got == want
        for i in range(9):
            order = list(results)
            rng.shuffle(order)
            for mode in order:
                _, flags = results[mode]
                exe = t/"bench_build"
                exe.unlink(missing_ok=True)
                start = time.perf_counter_ns()
                subprocess.run([a.firin.resolve(),ROOT/"verify_typed_stack.stc","-o",exe,*flags],
                               check=True,timeout=120,capture_output=True)
                compile_samples[mode].append(time.perf_counter_ns()-start)
                assert run(exe,raw)==want
        cpu = next((x.split(":",1)[1].strip() for x in pathlib.Path("/proc/cpuinfo").read_text().splitlines()
                    if x.startswith("model name")), "unknown")
        print("BOOTSTRAP_DIAGNOSTIC",json.dumps({"sha":os.environ.get("EXPECTED","unknown"),
              "stage0":os.environ.get("CC","unknown"),"os":platform.platform(),"cpu":cpu,
              "workload":"4096 typed instructions; Python subprocess wall; no rivals",
              "execution":{m:timings(s) for m,s in samples.items()},
              "compilation":{m:timings(s) for m,s in compile_samples.items()}},sort_keys=True),flush=True)
    print("FULL_TYPED_IR NOT_RUN; FULL_SELFHOST NOT_RUN; FROZEN_5X NOT_RUN")

if __name__=="__main__":
    main()
