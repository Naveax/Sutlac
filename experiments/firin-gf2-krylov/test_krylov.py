"""Krylov rank/annihilation proof and differential native kernel evidence."""
import ctypes as C,json,os,pathlib,random,statistics,subprocess,sys,tempfile,time
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v88'))
from gf2 import step,compose,power,apply,MASK
def derive():
    rows=[0]*64;coeff=[0]*64;v=1;rank=0
    for i in range(64):
        x=v;p=1<<i
        for k in range(63,-1,-1):
            if not x>>k&1:continue
            if rows[k]:x^=rows[k];p^=coeff[k]
            else:rows[k]=x;coeff[k]=p;rank+=1;break
        v=step(v)
    assert rank==64
    p=0;x=v
    for k in range(63,-1,-1):
        if x>>k&1:x^=rows[k];p^=coeff[k]
    assert x==0 and p==0x013ed4a358913201
    for i in range(64):
        x=1<<i;y=0
        for j in range(64):
            if p>>j&1:y^=x
            x=step(x)
        assert x==y
    return p
def main():
    poly=derive();rng=random.Random(90091);checks=0
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    with tempfile.TemporaryDirectory() as t:
        so=pathlib.Path(t)/'k.so'
        subprocess.run([os.getenv('CC','cc'),'-O3','-shared','-fPIC',str(R/'krylov.c'),str(R.parent/'firin-native-v89'/'gf2_native.c'),'-o',str(so)],check=True)
        lib=C.CDLL(str(so));u=C.c_uint64;ptr=C.POINTER(u)
        base=tuple(step(1<<i) for i in range(64));m=base;flat=[]
        for _ in range(64):flat.extend(m);m=compose(m,m)
        full=(u*4096)(*flat);small=(u*64)()
        lib.gf2_poly_table.argtypes=[ptr];lib.gf2_poly_table.restype=None;lib.gf2_poly_table(small)
        f=lib.gf2_poly_jump;f.argtypes=[ptr,u,u];f.restype=u
        g=lib.gf2_poly_small;g.argtypes=[u,u];g.restype=u
        for n in (0,1,2,3,8,64,127,1024,4096,1<<40,1<<63,MASK,*[rng.getrandbits(64) for _ in range(64)]):
            oracle=power(base,n)
            for x in (0,1,MASK,*[rng.getrandbits(64) for _ in range(16)]):
                expected=apply(oracle,x);assert f(small,n,x)==g(n,x)==expected
                checks+=1
        print('KRYLOV_NATIVE',checks,'PASS rank=64 annihilation_basis=64 polynomial='+hex(poly),flush=True)
        h=lib.gf2_repeat;h.argtypes=[C.c_uint,ptr,ptr,u,u,C.c_uint];h.restype=u
        rows=[];reps=64
        for n in (0,1,8,64,127,1024,4096,1048576,1<<40,MASK):
            modes=[0,1,2]+([3] if n<=4096 else [])
            samples={m:[] for m in modes};x=rng.getrandbits(64)
            expected=h(0,full,small,n,x,reps)
            for _ in range(31):
                order=modes[:];rng.shuffle(order)
                for mode in order:
                    start=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
                    result=h(mode,full,small,n,x,reps)
                    ns=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-start
                    assert result==expected;samples[mode].append(ns)
            row={'n':n,'reps':reps,'p50_ns_per_call':{m:statistics.median(v)/reps for m,v in samples.items()},'raw_ns_per_batch':samples}
            rows.append(row);print('KRYLOV_BENCH',json.dumps({k:v for k,v in row.items() if k!='raw_ns_per_batch'}),flush=True)
        report={'head':os.getenv('EXPECTED','local'),'cpuinfo':pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0],
                'checks':checks,'rank':64,'basis_checks':64,'polynomial':hex(poly),
                'full_table_bytes':C.sizeof(full),'power_table_bytes':C.sizeof(small),'polynomial_bytes':8,
                'modes':{'0':'V89 full matrix table','1':'polynomial power table','2':'polynomial only','3':'direct loop'},'rows':rows}
        (R/'krylov_report.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
