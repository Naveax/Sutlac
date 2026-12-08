import ctypes as C,json,os,pathlib,random,statistics,subprocess,sys,tempfile,time
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v88'))
from gf2 import step,compose,power,apply,MASK
D=(1<<64)|0x013ed4a358913201
def div(x):
    q=0
    for i in range(x.bit_length()-1,63,-1):
        if x>>i&1:x^=D<<(i-64);q^=1<<(i-64)
    return q,x
def main():
    assert div(1<<128)[0]==0x1013fd0cd417496dc
    rng=random.Random(92094);u=C.c_uint64;ptr=C.POINTER(u)
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    with tempfile.TemporaryDirectory() as t:
        so=pathlib.Path(t)/'hw.so'
        subprocess.run([os.getenv('CC','cc'),'-O3','-Wall','-Wextra','-Werror','-shared','-fPIC',str(R/'pclmul.c'),str(R.parent/'firin-gf2-krylov'/'krylov.c'),str(R.parent/'firin-native-v89'/'gf2_native.c'),'-o',str(so)],check=True)
        lib=C.CDLL(str(so));lib.gf2_pclmul_available.restype=C.c_int;hw=bool(lib.gf2_pclmul_available())
        f=lib.gf2_reduce_dispatch;f.argtypes=[u,u];f.restype=u
        g=lib.gf2_reduce_scalar;g.argtypes=[u,u];g.restype=u
        cases=[0,(1<<128)-1,*[1<<i for i in range(128)],*[rng.getrandbits(128) for _ in range(10000)]]
        for x in cases:assert f(x>>64,x&MASK)==g(x>>64,x&MASK)==div(x)[1]
        base=tuple(step(1<<i) for i in range(64));m=base;flat=[]
        for _ in range(64):flat.extend(m);m=compose(m,m)
        full=(u*4096)(*flat);small=(u*64)()
        lib.gf2_poly_table.argtypes=[ptr];lib.gf2_poly_table.restype=None;lib.gf2_poly_table(small)
        h=lib.gf2_hw_jump;h.argtypes=[ptr,u,u,C.c_int,C.c_int];h.restype=u
        checks=0
        for n in (0,1,2,3,8,64,127,1024,4096,1<<40,1<<63,MASK,*[rng.getrandbits(64) for _ in range(64)]):
            oracle=power(base,n)
            for x in (0,1,MASK,*[rng.getrandbits(64) for _ in range(16)]):
                expected=apply(oracle,x)
                for smallmode in (0,1):
                    for force in (0,1):assert h(small,n,x,smallmode,force)==expected
                checks+=1
        print('PCLMUL_NATIVE',len(cases),'reduction',checks,'jump inputs PASS hardware',hw,flush=True)
        repeat=lib.gf2_hw_repeat;repeat.argtypes=[C.c_uint,ptr,ptr,u,u,C.c_uint];repeat.restype=u
        rows=[];reps=128
        for n in (0,1,8,64,127,1024,4096,1048576,1<<40,MASK):
            modes=[0,1,2]+([3] if n<=4096 else [])+([4,5] if hw else [])
            samples={m:[] for m in modes};x=rng.getrandbits(64);expected=repeat(0,full,small,n,x,reps)
            for _ in range(36):
                order=modes[:];rng.shuffle(order)
                for mode in order:
                    start=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
                    result=repeat(mode,full,small,n,x,reps)
                    elapsed=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-start
                    assert result==expected
                    if _>=5:samples[mode].append(elapsed)
            row={'n':n,'reps':reps,'p50_ns_per_call':{m:statistics.median(v)/reps for m,v in samples.items()},'raw':samples}
            rows.append(row);print('PCLMUL_BENCH',json.dumps({k:v for k,v in row.items() if k!='raw'}),flush=True)
        (R/'pclmul_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'cpuinfo':pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0],'hardware':hw,'reduction_checks':len(cases),'jump_checks':checks,'modes':{'0':'full table','1':'scalar 512B table','2':'scalar polynomial','3':'direct loop','4':'hardware 512B table','5':'hardware polynomial'},'rows':rows},indent=2))
if __name__=='__main__':main()
