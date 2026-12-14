"""Independent full-width oracle and preserved registers; FFI-inclusive diagnostic."""
from pathlib import Path
import ctypes,random,time,statistics,json,sys
mode=sys.argv[1];assert mode in ("period","closed")
tag="S181" if mode=="period" else "S182"
lib=ctypes.CDLL(str(Path(sys.argv[2]).resolve()))
names=("base","odd","period","bounded") if mode=="period" else ("base","zero","mask","both")
fs=[];ab=[]
for name in names:
    f=getattr(lib,name);f.argtypes=[ctypes.c_uint64]*3;f.restype=ctypes.c_uint64;fs.append(f)
    f=getattr(lib,"abi_"+name);f.argtypes=[ctypes.c_uint64]*3;f.restype=ctypes.c_int;ab.append(f)
M=(1<<64)-1;r=random.Random(18101)
def floor(n,m,a,b):
    s=0
    while True:
        q,a=divmod(a,m);s+=n*(n-1)//2*q
        q,b=divmod(b,m);s+=n*q
        y=a*n+b
        if y<m:return s
        n,b=divmod(y,m);m,a=a,m
rows=set()
for k in range(63):
    period=1<<(64-k)
    for a in ((3<<k)&M,(5<<k)&M,(-3<<k)&M):
        for n in (0,1,2,127,255,256,32768,32769,period//2-1,period//2,period//2+1,period-2,period-1,period,period+1,M):
            if 0<=n<=M:rows.add((n,r.getrandbits(64),a))
if mode=="closed":
    for n in (0,1,2,3,127,256,32749,1<<63,M):
        for a in (0,1,M,1<<63,256,(-256)&M):
            for _ in range(16):rows.add((n,r.getrandbits(64),a))
for _ in range(4096):rows.add(tuple(r.getrandbits(64) for _ in range(3)))
for _ in range(4096):rows.add((r.randrange(32770),r.getrandbits(64),r.getrandbits(64)))
assert len(rows)==(11210 if mode=="period" else 12074)
for row in sorted(rows):
    n,x,a=row;want=sum((floor(n,1<<b,a,x)&1)<<b for b in range(64))
    for f,g in zip(fs,ab):assert f(*row)==want,(row,f.__name__,want,f(*row));assert g(*row)==1,(row,g.__name__)
print(tag+"_NATIVE",len(rows),"oracle",len(rows)*len(fs),"abi",len(rows)*len(fs),"PASS",flush=True)
ns=(127,32749,1048576,4194304,16777216,1<<40,1<<63,(1<<63)+1,M-32748,M-1,M) if mode=="period" else (0,1,2,3,127,256,20000,32749,1048576,1<<63,M)
strides=(3,22,(-3)&M,0x9e3779b97f4a7c15,0x123456789abcdef,3<<48) if mode=="period" else (0,1,M,256,(-256)&M,1<<63,22,0x9e3779b97f4a7c15)
for n in ns:
    for a in strides:
        inp=[(n,r.getrandbits(64),a) for _ in range(128)];samples=[[] for _ in fs]
        for j in range(9):
            order=list(range(len(fs)));r.shuffle(order)
            for k in order:
                f=fs[k];t=time.perf_counter_ns();z=0
                for v in inp:z^=f(*v)
                elapsed=time.perf_counter_ns()-t
                if j>=2:samples[k].append(elapsed/len(inp))
        print(tag+"_RAW",json.dumps({"n":n,"a":a,"ns":samples}),flush=True)
