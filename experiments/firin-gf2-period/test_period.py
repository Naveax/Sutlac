import ctypes as C,json,math,os,pathlib,random,statistics,subprocess,sys,tempfile,time
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v88'))
from gf2 import step,compose,power,apply,MASK
RED=0x013ed4a358913201
def mul(a,b):
    z=0
    while b:
        if b&1:z^=a
        b>>=1;a=((a<<1)&MASK)^(RED if a>>63 else 0)
    return z
def ppower(n):
    p=1;a=2
    while n:
        if n&1:p=mul(p,a)
        n>>=1
        if n:a=mul(a,a)
    return p
def inverse(x):
    for k in (17,34):x^=(x<<k)&MASK
    for k in (7,14,28,56):x^=x>>k
    for k in (13,26,52):x^=(x<<k)&MASK
    return x
def prove():
    factors=(3,5,17,257,641,65537,6700417)
    assert math.prod(factors)==MASK
    assert all(all(p%d for d in range(2,math.isqrt(p)+1)) for p in factors)
    assert ppower(MASK)==1 and all(ppower(MASK//p)!=1 for p in factors)
    for i in range(64):
        x=1<<i;y=x;v=0
        for j in range(64):
            if RED>>j&1:v^=y
            y=step(y)
        assert y==v and inverse(step(x))==step(inverse(x))==x
    base=tuple(step(1<<i) for i in range(64))
    assert power(base,MASK)==tuple(1<<i for i in range(64))
    assert all(power(base,MASK//p)!=tuple(1<<i for i in range(64)) for p in factors)
    assert mul(2,(1<<63)|(RED>>1))==1
    print('PERIOD_PROOF exact_order',MASK,'prime_factors',len(factors),'basis',64,flush=True)
    return base
def main():
    base=prove();rng=random.Random(93095);u=C.c_uint64;ptr=C.POINTER(u)
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    with tempfile.TemporaryDirectory() as t:
        so=pathlib.Path(t)/'period.so'
        paths=[R/'period.c',R.parent/'firin-gf2-pclmul'/'pclmul.c',R.parent/'firin-gf2-krylov'/'krylov.c',R.parent/'firin-native-v89'/'gf2_native.c']
        subprocess.run([os.getenv('CC','cc'),'-O3','-Wall','-Wextra','-Werror','-shared','-fPIC',*map(str,paths),'-o',str(so)],check=True)
        lib=C.CDLL(str(so));lib.gf2_pclmul_available.restype=C.c_int;hw=bool(lib.gf2_pclmul_available())
        flat=[];m=base
        for _ in range(64):flat.extend(m);m=compose(m,m)
        full=(u*4096)(*flat);fwd=(u*64)();inv=(u*64)()
        for name,table in [('gf2_poly_table',fwd),('gf2_inverse_table',inv)]:
            fn=getattr(lib,name);fn.argtypes=[ptr];fn.restype=None;fn(table)
        assert all(mul(fwd[i],inv[i])==1 for i in range(64))
        fn=lib.gf2_period_jump;fn.argtypes=[C.c_uint,ptr,ptr,ptr,u,u];fn.restype=u
        checks=0
        ns=sorted({0,1,2,3,4,5,7,8,9,64,127,4096,1<<40,1<<63,*[MASK-i for i in range(16)],*[rng.getrandbits(64) for _ in range(64)]})
        for n in ns:
            matrix=power(base,n)
            for x in (0,1,MASK,*[rng.getrandbits(64) for _ in range(16)]):
                expected=apply(matrix,x)
                for mode in range(3):assert fn(mode,full,fwd,inv,n,x)==expected
                checks+=1
        print('PERIOD_NATIVE',checks,'jump inputs PASS modes=3 hardware',hw,flush=True)
        repeat=lib.gf2_period_repeat;repeat.argtypes=[C.c_uint,ptr,ptr,ptr,u,u,C.c_uint];repeat.restype=u
        rows=[];reps=128
        for n in (0,1,8,64,127,1<<20,1<<40,0xf0f0f0f0f0f0f0f0,MASK-1024,MASK-8,MASK-4,MASK-1,MASK):
            modes=[0,1,6,7,8]+([4] if hw else [])
            vals={m:[] for m in modes};x=rng.getrandbits(64);expected=repeat(0,full,fwd,inv,n,x,reps)
            for j in range(36):
                order=modes[:];rng.shuffle(order)
                for mode in order:
                    start=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW);v=repeat(mode,full,fwd,inv,n,x,reps);ns=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-start
                    assert v==expected
                    if j>=5:vals[mode].append(ns)
            row={'n':n,'reps':reps,'p50_ns_per_call':{m:statistics.median(v)/reps for m,v in vals.items()},'raw':vals}
            rows.append(row);print('PERIOD_BENCH',json.dumps({k:v for k,v in row.items() if k!='raw'}),flush=True)
        (R/'period_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'cpuinfo':pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0],'checks':checks,'exact_order':MASK,'hardware':hw,'modes':{'0':'full table','1':'scalar forward table','4':'hardware forward table','6':'period with full table','7':'period with scalar forward/inverse tables','8':'period with hardware forward/inverse tables'},'rows':rows},indent=2))
if __name__=='__main__':main()
