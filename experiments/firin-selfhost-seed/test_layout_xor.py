"""Independent native record-layout and XOR interval gates."""
import functools
import operator
import os
import pathlib
import random
import subprocess
import sys
import tempfile
from test_bootstrap_slices import MAX, pack, run

ROOT=pathlib.Path(__file__).parent
LIMIT=(1<<32)-1
def layout(fields):
    if len(fields)>64:return 65,b""
    offsets=[];end=0;maximum=1
    for size,align in fields:
        if not (size>0 and 1<=align<=4096 and align&(align-1)==0):
            return 65,b""
        end=(end+align-1)&-align
        offsets.append(end);end+=size;maximum=max(maximum,align)
        if end>LIMIT:return 65,b""
    end=(end+maximum-1)&-maximum
    if end>LIMIT:return 65,b""
    return 0,pack(*offsets,end,maximum)
def parity(lo,hi):
    # Independent count of set bits at each position (arbitrary precision).
    if lo>hi:return 65,b""
    def ones(n,b):
        half=1<<b;cycle=2*half
        return (n//cycle)*half+max(0,n%cycle-half)
    value=sum(((ones(hi+1,b)-ones(lo,b))&1)<<b for b in range(64))
    return 0,pack(value)
def main():
    cc=pathlib.Path(sys.argv[1]).resolve()
    rng=random.Random(0xB04B12)
    fields=[[],[(1,1)],[(1,1),(8,8),(2,2)],[(LIMIT,1)],[(LIMIT,2)],[(MAX,1)],
            [(1,0)],[(1,3)],[(0,1)],[(1,8192)],[(1,MAX)],[(1,1)]*64,[(1,1)]*65,
            [(LIMIT-3,4),(1,4)]]
    for _ in range(300):
        fields.append([(rng.randrange(1,65536),1<<rng.randrange(13)) for _ in range(rng.randrange(65))])
        fields.append([(rng.getrandbits(64),rng.randrange(0,8193)) for _ in range(rng.randrange(1,6))])
    spans=[(0,0),(0,MAX),(MAX,MAX),(MAX-1,MAX),(MAX,0),(1,0),(0,1),(0,2),(0,3)]
    for _ in range(400):
        lo=rng.getrandbits(64);hi=min(MAX,lo+rng.randrange(1024))
        brute=functools.reduce(operator.xor,range(lo,hi+1),0)
        assert parity(lo,hi)==(0,pack(brute))
        spans.append((lo,hi))
        x,y=sorted((rng.getrandbits(64),rng.getrandbits(64)))
        spans.append((x,y))
    with tempfile.TemporaryDirectory() as td:
        for mode,flags in [("scalar",["--no-opt"]),("optimized",[]),("adaptive",["--auto-v109"])]:
            a,b=pathlib.Path(td)/(mode+"_layout"),pathlib.Path(td)/(mode+"_xor")
            for name,out in [("record_layout",a),("xor_interval",b)]:
                subprocess.run([cc,ROOT/(name+".stc"),"-o",out,*flags],check=True,timeout=120)
            for f in fields:
                data=pack(len(f),*(w for pair in f for w in pair))
                assert run(a,data)==layout(f),(mode,f)
            for lo,hi in spans:
                assert run(b,pack(lo,hi))==parity(lo,hi),(mode,lo,hi)
            for exe,data in [(a,b""),(a,pack(1,2)),(b,b""),(b,pack(1))]:
                assert run(exe,data)==(74,b"")
            print("LAYOUT_XOR",mode,"layout",len(fields)+2,"xor",len(spans)+2,"PASS",flush=True)
            emitter=pathlib.Path(td)/(mode+"_emit")
            native=pathlib.Path(td)/(mode+"_native")
            subprocess.run([cc,ROOT/"emit_binary_write.stc","-o",emitter,*flags],check=True,timeout=120)
            count=0
            for op in range(1,5):
                for x,y in [(0,0),(MAX,1),(1,MAX),(MAX,MAX),(1<<63,2),*[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(80)]]:
                    status,data=run(emitter,pack(op,x,y))
                    assert status==0 and len(data)==264 and data[:4]==b"\x7fELF"
                    assert run(emitter,pack(op,x,y))==(0,data)
                    native.write_bytes(data);native.chmod(0o700)
                    want=[x+y,x-y,x^y,x*y][op-1]&MAX
                    assert run(native,b"")==(0,pack(want))
                    count+=1
            for data,status in [(pack(0,1,2),65),(pack(5,1,2),65),(pack(1,2),74)]:
                assert run(emitter,data)==(status,b"");count+=1
            p=subprocess.run([native],stdin=subprocess.DEVNULL,stderr=subprocess.PIPE,
                             preexec_fn=lambda:os.close(1),timeout=5)
            assert (p.returncode,p.stderr)==(74,b"");count+=1
            print("FULL_WIDTH_ELF",mode,count,"PASS",flush=True)
    print("FULL_RECORDS NOT_RUN; OPTIMIZER_PORT NOT_RUN; FROZEN_5X NOT_RUN")
if __name__=="__main__":main()
