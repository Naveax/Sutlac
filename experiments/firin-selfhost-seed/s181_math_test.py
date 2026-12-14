"""S181 reference-only math; compare exact S171 opcode with full-width independent oracle."""
from pathlib import Path
import ctypes,random,time,statistics,json,sys,os,subprocess,tempfile
from s178_sse2_probe import generate
ROOT=Path(__file__).resolve().parent
def main():
    cc=os.environ["CC"];assert cc in ("gcc","clang")
    cwd=Path.cwd();aff=os.sched_getaffinity(0);os.sched_setaffinity(0,{min(aff)})
    try:
        with tempfile.TemporaryDirectory(prefix="s181-math-") as t:
            os.chdir(t);generate()
            Path("base.S").write_text('.intel_syntax noprefix\n.text\n.global base\n.type base,@function\nbase:\n push rdi\n push rsi\n push rdx\n .incbin "base.bin"\n pop rax\n ret\n.section .note.GNU-stack,"",@progbits\n')
            subprocess.run([cc,"-O3","-Wall","-Wextra","-Werror","-march=native","-shared","-fPIC",ROOT/"s181_period.c","base.S","-o","probe.so"],check=True)
            check(Path("probe.so").resolve())
    finally:os.chdir(cwd);os.sched_setaffinity(0,aff)
def check(path):
    lib=ctypes.CDLL(str(path));names=("base","period_normal","period_reduce","period_complement","period_reverse");fs=[]
    for name in names:
        f=getattr(lib,name);f.argtypes=[ctypes.c_uint64]*3;f.restype=ctypes.c_uint64;fs.append(f)
    M=(1<<64)-1;r=random.Random(181)
    def floor(n,m,a,b):
        s=0
        while True:
            q,a=divmod(a,m);s+=n*(n-1)//2*q
            q,b=divmod(b,m);s+=n*q
            y=a*n+b
            if y<m:return s
            n,b=divmod(y,m);m,a=a,m
    rows=set()
    for n in (0,1,2,3,127,256,32749,32768,32769,1<<32,1<<63,M):
        for k in range(64):
            for a in (1<<k,(-(1<<k))&M):rows.add((n,r.getrandbits(64),a))
    for _ in range(4096):rows.add(tuple(r.getrandbits(64) for _ in range(3)))
    for _ in range(2048):rows.add((r.randrange(32770),r.getrandbits(64),r.getrandbits(64)))
    assert len(rows)==7680
    for row in sorted(rows):
        n,x,a=row;want=sum((floor(n,1<<b,a,x)&1)<<b for b in range(64))
        for f in fs:assert f(*row)==want,(row,f.__name__,want,f(*row))
    print("S181_ORACLE",len(rows),len(rows)*len(fs),"PASS",flush=True)
    for n in (127,32749,1048576,4194304,16777216,1<<40,M):
        for a in (3,22,(-3)&M,0x9e3779b97f4a7c15,0x123456789abcdef):
            rows=[(n,r.getrandbits(64),a) for _ in range(128)];samples=[[] for _ in fs]
            for j in range(9):
                order=list(range(len(fs)));r.shuffle(order)
                for k in order:
                    f=fs[k];t=time.perf_counter_ns();z=0
                    for v in rows:z^=f(*v)
                    elapsed=time.perf_counter_ns()-t
                    if j>=2:samples[k].append(elapsed/len(rows))
            print("S181_MATH_RAW",json.dumps({"n":n,"a":a,"ns":samples}),flush=True)
if __name__=="__main__":main()
