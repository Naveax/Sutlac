"""Independent matrix oracle; separate context creation, prepare, hot and inclusive timings."""
import ctypes as C,json,os,pathlib,random,statistics,subprocess,sys,tempfile,time
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-gf2-period'))
from test_period import prove,apply,power,compose,MASK,mul
u=C.c_uint64;ptr=C.POINTER(u)
class Prepared(C.Structure):
    _fields_=[('exponent',u),('polynomial',u),('kind',C.c_uint)]
def main():
    base=prove();rng=random.Random(100101);os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    clock=lambda:time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
    with tempfile.TemporaryDirectory() as tmp:
        so=pathlib.Path(tmp)/'dispatch.so'
        paths=[R/'dispatch.c',R.parent/'firin-gf2-period'/'period.c',R.parent/'firin-gf2-krylov'/'krylov.c',R.parent/'firin-native-v89'/'gf2_native.c']
        subprocess.run([os.getenv('CC','cc'),'-O3','-Wall','-Wextra','-Werror','-shared','-fPIC',*map(str,paths),'-o',str(so)],check=True)
        lib=C.CDLL(str(so))
        def fn(name,args,result):
            f=getattr(lib,name);f.argtypes=args;f.restype=result;return f
        ctx=C.c_void_p;plan=C.POINTER(Prepared)
        create=fn('gf2_dispatch_create',[C.c_int],ctx);destroy=fn('gf2_dispatch_destroy',[ctx],None)
        hardware=fn('gf2_dispatch_hardware',[ctx],C.c_int)
        available=fn('gf2_pclmul_available',[],C.c_int)
        jump=fn('gf2_dispatch_jump',[ctx,ptr,ptr,u,u],u)
        prep=fn('gf2_dispatch_prepare',[ctx,ptr,ptr,u,plan],None)
        execute=fn('gf2_dispatch_apply',[plan,u],u)
        batch=fn('gf2_dispatch_batch',[C.c_uint,ctx,ptr,ptr,ptr,u,u,C.c_uint],u)
        hot=fn('gf2_dispatch_prepared_batch',[plan,u,C.c_uint],u)
        vary=fn('gf2_dispatch_vary',[ctx,ptr,ptr,ptr,C.c_uint,u],u)
        flat=[];m=base
        for _ in range(64):flat.extend(m);m=compose(m,m)
        full=(u*4096)(*flat);fwd=(u*64)();inv=(u*64)()
        fn('gf2_poly_table',[ptr],None)(fwd);fn('gf2_inverse_table',[ptr],None)(inv)
        assert all(mul(fwd[i],inv[i])==1 for i in range(64))
        auto=create(0);scalar=create(1);assert auto and scalar
        hw=hardware(auto);assert hw==available() and hardware(scalar)==0
        try:
            checks=0;ns=sorted({0,1,2,4,5,7,8,9,64,127,1<<20,1<<40,1<<63,*[MASK-i for i in range(17)],*[rng.getrandbits(64) for _ in range(64)]})
            for n in ns:
                m=power(base,n);p=Prepared();q=Prepared()
                prep(auto,fwd,inv,n,C.byref(p));prep(scalar,fwd,inv,n,C.byref(q))
                assert (p.exponent,p.polynomial,p.kind)==(q.exponent,q.polynomial,q.kind)
                for x in (0,1,MASK,*[rng.getrandbits(64) for _ in range(16)]):
                    expected=apply(m,x)
                    assert jump(auto,fwd,inv,n,x)==jump(scalar,fwd,inv,n,x)==execute(C.byref(p),x)==execute(C.byref(q),x)==expected
                    checks+=1
            # Varied exponent stream, not a fixed-n microbenchmark.
            varied=ns[:32]+[rng.getrandbits(64) for _ in range(32)]
            arr=(u*len(varied))(*varied);expected=seed=rng.getrandbits(64)
            for n in varied:expected=apply(power(base,n),expected)^0x9e3779b97f4a7c15
            assert vary(auto,fwd,inv,arr,len(varied),seed)==vary(scalar,fwd,inv,arr,len(varied),seed)==expected
            print('DISPATCH_NATIVE',checks,'paired inputs PASS varied',len(varied),'hardware',hw,'forced_scalar PASS',flush=True)
            init=[]
            for _ in range(36):
                start=clock();d=create(0);elapsed=clock()-start;assert d;destroy(d);init.append(elapsed)
            rows=[]
            for n in (0,1,8,64,127,1<<20,1<<40,0xf0f0f0f0f0f0f0f0,MASK-1024,MASK-8,MASK-4,MASK-1,MASK):
                p=Prepared();prep(auto,fwd,inv,n,C.byref(p))
                prepare=[]
                for _ in range(36):
                    start=clock();prep(auto,fwd,inv,n,C.byref(p));prepare.append(clock()-start)
                for reps in (1,16,128):
                    x=rng.getrandbits(64);expected=batch(0,auto,full,fwd,inv,n,x,reps)
                    modes={'full':lambda:batch(0,auto,full,fwd,inv,n,x,reps),
                           'old_period':lambda:batch(8,auto,full,fwd,inv,n,x,reps),
                           'cached':lambda:batch(9,auto,full,fwd,inv,n,x,reps),
                           'forced_scalar':lambda:batch(9,scalar,full,fwd,inv,n,x,reps),
                           'prepare_inclusive':lambda:batch(10,auto,full,fwd,inv,n,x,reps),
                           'prepared_hot':lambda:hot(C.byref(p),x,reps)}
                    vals={k:[] for k in modes}
                    for j in range(36):
                        order=list(modes);rng.shuffle(order)
                        for k in order:
                            start=clock();got=modes[k]();elapsed=clock()-start
                            assert got==expected,(n,reps,k)
                            if j>=5:vals[k].append(elapsed)
                    row={'n':n,'reps':reps,'p50_ns_per_call':{k:statistics.median(v)/reps for k,v in vals.items()},'prepare_p50_ns_ctypes_included':statistics.median(prepare[5:]),'prepare_raw':prepare[5:],'raw':vals}
                    rows.append(row);print('DISPATCH_BENCH',json.dumps({k:v for k,v in row.items() if k not in ('raw','prepare_raw')}),flush=True)
            (R/'dispatch_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'cpuinfo':pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0],'checks':checks,'varied':len(varied),'hardware':hw,'context_create_ns_ctypes_included':init[5:],'rows':rows},indent=2))
        finally:destroy(auto);destroy(scalar)
if __name__=='__main__':main()
