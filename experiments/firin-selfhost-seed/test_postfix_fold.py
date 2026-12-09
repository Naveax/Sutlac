"""Independent tree-fold oracle and native before/after execution."""
import pathlib
import random
import struct
import subprocess
import sys
import tempfile
from test_bootstrap_slices import MAX,pack,run

ROOT=pathlib.Path(__file__).parent
def binary(op,a,b):
    return [a+b,a-b,a*b,a^b][op-2]&MAX
def flatten(t):
    if t[0] in (1,6):return [(t[0],t[1])]
    return flatten(t[1])+flatten(t[2])+[(t[0],0)]
def fold(t):
    if t[0] in (1,6):return t
    a,b=fold(t[1]),fold(t[2])
    if a[0]==b[0]==1:return (1,binary(t[0],a[1],b[1]))
    return (t[0],a,b)
def value(t,vs):
    if t[0]==1:return t[1]
    if t[0]==6:return vs[t[1]]
    return binary(t[0],value(t[1],vs),value(t[2],vs))
def payload(ir):return pack(len(ir),*(x for row in ir for x in row))
def main():
    default,wide=map(lambda x:pathlib.Path(x).resolve(),sys.argv[1:])
    rng=random.Random(0xF01D128)
    def gen(d):
        if not d or rng.randrange(4)==0:return (1,rng.getrandbits(64)) if rng.randrange(3) else (6,rng.randrange(26))
        return (rng.randrange(2,6),gen(d-1),gen(d-1))
    trees=[(1,0),(6,25),(2,(1,MAX),(1,1)),(3,(1,0),(1,MAX)),
           (4,(1,MAX),(1,MAX)),(5,(6,25),(6,25)),(4,(6,25),(1,0)),
           (2,(6,0),(4,(1,2),(1,3)))]
    trees += [gen(6) for _ in range(160)]
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);emitter=t/"emit";before=t/"before";after=t/"after"
        subprocess.run([wide,ROOT/"emit_input_expression.stc","-o",emitter,"--wide-live-alloc"],check=True,timeout=120)
        for mode,flags in [("scalar",["--no-opt"]),("optimized",[]),("adaptive",["--auto-v109"])]:
            optimizer=t/mode
            subprocess.run([default,ROOT/"fold_postfix_constants.stc","-o",optimizer,*flags],check=True,timeout=120)
            original=folded=cases=0
            for tree in trees:
                ir=flatten(tree);want=flatten(fold(tree))
                status,data=run(optimizer,payload(ir));assert status==0 and data==payload(want)
                assert run(optimizer,data)==(0,data)
                assert [x for x in ir if x[0]==6]==[x for x in want if x[0]==6]
                for p,raw in [(before,payload(ir)),(after,data)]:
                    status,elf=run(emitter,raw);assert status==0 and elf[:4]==b"\x7fELF"
                    p.write_bytes(elf);p.chmod(0o700)
                assert after.stat().st_size<=before.stat().st_size
                original+=before.stat().st_size;folded+=after.stat().st_size
                n=max((v+1 for op,v in ir if op==6),default=0)
                for vs in [[0]*26,[MAX]*26,[rng.getrandbits(64) for _ in range(26)]]:
                    expected=(0,pack(value(tree,vs)))
                    assert run(before,pack(*vs[:n]))==run(after,pack(*vs[:n]))==expected
                    cases+=1
                if n:assert run(before,pack(*([0]*(n-1))))==run(after,pack(*([0]*(n-1))))==(74,b"")
            invalid=[(pack(0),65),(pack(4096),65),(pack(1,6,26),65),(pack(1,5,0),65),
                     (pack(1,7,0),65),(pack(2,1,2,1,3),65),(pack(3,1,2,1,3,2,1),65),
                     (pack(1,1),74),(b"",74)]
            for data,status in invalid:assert run(optimizer,data)==(status,b"")
            # Maximum 4095 postfix operations: 2048 ones joined by ADD.
            chain=[(1,1)]+[(1,1),(2,0)]*2047
            assert run(optimizer,payload(chain))==(0,payload([(1,2048)]))
            print("POSTFIX_FOLD",mode,len(trees),"programs",cases,"native differential",len(invalid),"rejects",
                  "max_ir 4095 PASS","ELF_BYTES",original,folded,flush=True)
    print("GENERAL_OPTIMIZER_PORT NOT_RUN; FROZEN_5X NOT_RUN")
if __name__=="__main__":main()
