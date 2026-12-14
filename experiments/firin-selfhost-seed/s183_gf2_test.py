"""S183 GF2 reference prototypes only; no runtime or frozen performance promotion."""
from pathlib import Path
import ctypes,random,statistics,json,sys,os,tempfile,subprocess,struct
U=ctypes.c_uint64;M=(1<<64)-1
ROOT=Path(__file__).resolve().parent
def check(path):
    lib=ctypes.CDLL(str(path));lib.initialize.restype=U;init=lib.initialize();lib.table_bytes.argtypes=[ctypes.c_uint];lib.table_bytes.restype=U
    names=("basis_run","state_run","exponent_run","combo_run");fs=[]
    for name in names:
        f=getattr(lib,name);f.argtypes=[U,U];f.restype=U;fs.append(f)
    lib.measure.argtypes=[ctypes.c_uint,U,ctypes.POINTER(U),ctypes.c_size_t,ctypes.c_uint,ctypes.POINTER(U)];lib.measure.restype=U
    def step(x):
        x^=(x<<13)&M;x^=x>>7;x^=(x<<17)&M;return x
    def apply(m,x):
        y=0
        while x:
            v=x&-x;y^=m[v.bit_length()-1];x^=v
        return y
    p=[[step(1<<k) for k in range(64)]]
    for _ in range(63):p.append([apply(p[-1],x) for x in p[-1]])
    def oracle(n,x):
        for k in range(64):
            if n>>k&1:x=apply(p[k],x)
        return x
    assert all(oracle(M,1<<i)==1<<i for i in range(64))
    assert all(any(oracle(M//q,1<<i)!=1<<i for i in range(64)) for q in (3,5,17,257,641,65537,6700417))
    r=random.Random(183);ns=(0,1,8,32,33,255,256,257,1024,32749,1<<20,1<<40,1<<63,M-33,M-32,M-1,M,0xaaaaaaaaaaaaaaaa,0x123456789abcdef)
    rows={(n,x) for n in ns for x in (0,1,M,*[1<<k for k in range(64)])}
    rows.update((r.getrandbits(64),r.getrandbits(64)) for _ in range(4096))
    assert len(rows)==5350
    for n,x in sorted(rows):
        want=oracle(n,x)
        for f in fs:assert f(n,x)==want,(n,x,f.__name__)
    frozen=json.loads((ROOT.parent/"firin-native-v116"/"frozen_v110_gf2_inputs.json").read_text())
    assert len(frozen["rows"])==15
    for row in frozen["rows"]:
        n,i,x=struct.unpack("<3Q",bytes.fromhex(row["input"]));want=int.from_bytes(bytes.fromhex(row["checksum"]),"little")
        assert oracle(max(0,n-i),x)==want
        for f in fs:assert f(max(0,n-i),x)==want,(row,f.__name__)
    print("S183_ACCEPT",json.dumps({"rows":len(rows),"oracle":len(rows)*4,"frozen_oracle":60,"basis_period":64,"factors":7,"init_ns":init,"table_bytes":[lib.table_bytes(i) for i in range(4)]}),flush=True)
    for n in ns:
        xs=[r.getrandbits(64) for _ in range(128)];a=(U*len(xs))(*xs);want=sum(oracle(n,x) for x in xs)&M;reps=16;raw=[[] for _ in fs]
        for j in range(11):
            order=list(range(4));r.shuffle(order)
            for k in order:
                z=U();elapsed=lib.measure(k,n,a,len(xs),reps,ctypes.byref(z));assert z.value==(want*reps)&M
                if j>=4:raw[k].append(elapsed/(len(xs)*reps))
        print("S183_RAW",json.dumps({"n":n,"ns":raw}),flush=True)
def main():
    cc=os.environ["CC"];assert cc in ("gcc","clang")
    aff=os.sched_getaffinity(0);os.sched_setaffinity(0,{min(aff)})
    try:
        with tempfile.TemporaryDirectory(prefix="s183-") as t:
            so=Path(t)/"probe.so"
            subprocess.run([cc,"-O3","-Wall","-Wextra","-Werror","-march=native","-shared","-fPIC",ROOT/"s183_gf2.c","-o",so],check=True)
            check(so)
    finally:os.sched_setaffinity(0,aff)
if __name__=="__main__":main()
