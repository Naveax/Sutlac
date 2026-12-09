"""V118: exact u64 affine array elimination and frozen V110 comparison."""
import json,os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent;E=R.parent;V=E/'firin-native-v110'
sys.path.insert(0,str(V))
from fixtures import NAMES,fixture,words_for,sizes
from support import pack,run,digest,host
from final_bench import FLAGS,stats,compile_one
from goal import RIVALS
MASK=(1<<64)-1;OPT='--affine-array-v118';STATS=OPT+'-stats'
PROFILE=['--auto-v109','--floor-v116-period-adapt12','--gf2-fuse-sparse-v116']
def compile_stc(cc,p,src,flags,label):
    text=p/'case.stc';text.write_text(src);ex=p/label;ex.unlink(missing_ok=True)
    q=subprocess.run([cc,text,'-o',ex,*flags],capture_output=True,timeout=60)
    assert q.returncode==0,q.stderr
    return ex,q.stderr
def status(ex,data):
    q=subprocess.run([ex],input=data,capture_output=True,timeout=8)
    return q.returncode,q.stdout,q.stderr
def native(cc,p):
    rng=random.Random(118118);checks=equal=0
    for length in (1,2,7,127,512,2048,4096):
        text=f'''array arr[{length}]
let n=input64
let x=input64
let y=input64
let i=0
let j=0
let t=7
while j<{length}
set arr[j]=j*x+y
set j=j+1
end
while i<n
set t=t+arr[i]
set i=i+1
end
'''
        src=text+'write64 i\nwrite64 j\nwrite64 t\nexit 0\n'
        old,_=compile_stc(cc,p,src,['--no-opt'],'oracle')
        new,log=compile_stc(cc,p,src,[*PROFILE,OPT,STATS],'candidate')
        assert b'V118_AFFINE sites=1 virtual=1' in log,log
        for n in sorted({0,1,2,3,length//2,max(0,length-1),length,length+1,MASK}):
            for x,y in [(0,0),(1,MASK),(MASK,1),(MASK,MASK),(1<<63,1<<63),*[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(16)]]:
                data=pack([n,x,y])
                want=(0,pack([n,length,(7+n*y+x*n*(n-1)//2)&MASK]),b'') if n<=length else (76,b'',b'')
                assert status(new,data)==status(old,data)==want,(length,n,x,y)
                checks+=1
        for k in range(24):
            assert status(new,b'x'*k)==status(old,b'x'*k)==(74,b'',b'');checks+=1
        for flags in (['--no-opt'],['--no-virtual-array'],['--no-init-fold'],['--no-compose'],['--no-reduce'],['--no-reg-direct']):
            a,_=compile_stc(cc,p,src,[*PROFILE,*flags],'a')
            b,log=compile_stc(cc,p,src,[*PROFILE,*flags,OPT,STATS],'b')
            assert b'V118_AFFINE sites=0' in log and a.read_bytes()==b.read_bytes(),(flags,log)
            equal+=1
    text=fixture('simd_add_127')
    for bad in (text.replace('let i=0','let i=1'),text.replace('let j=0','let j=1'),text.replace('j<127','j<126'),text.replace('t+arr[i]','t^arr[i]'),text.replace('write64 t','write64 arr[0]'),text.replace('j*x+y','j*y+x').replace('let i=0','let i=1'),text.replace('let t=7','let t=arr[0]')):
        a,_=compile_stc(cc,p,bad,PROFILE,'a');b,log=compile_stc(cc,p,bad,[*PROFILE,OPT,STATS],'b')
        assert b'V118_AFFINE sites=0' in log and a.read_bytes()==b.read_bytes(),(bad,log);equal+=1
    print('V118_NATIVE',checks,'PASS',equal,'byte_equal',flush=True)
XOPT='--xor-array-v119';XSTATS=XOPT+'-stats';SOPT=XOPT+'-sse2'
def xor_expected(n,x,y):
    t=7
    for i in range(n):t^=(i*x+y)&MASK
    return t
def native_xor(cc,p,sse2=False):
    opt=SOPT if sse2 else XOPT
    rng=random.Random(119119);checks=equal=0
    for length in ((1,2,3,4,5,6,7,8,9,127,512,2048,4096) if sse2 else (1,2,7,127,512,2048,4096)):
        text=f'''array arr[{length}]
let n=input64
let x=input64
let y=input64
let i=0
let j=0
let t=7
while j<{length}
set arr[j]=j*x+y
set j=j+1
end
while i<n
set t=t^arr[i]
set i=i+1
end
'''
        src=text+'write64 i\nwrite64 j\nwrite64 t\nexit 0\n'
        old,_=compile_stc(cc,p,src,['--no-opt'],'oracle')
        new,log=compile_stc(cc,p,src,[*PROFILE,opt,XSTATS],'candidate')
        assert b'V119_XOR sites=1' in log,log
        if sse2: assert b'V119_XOR_SSE2 sites=1' in log,log
        for n in sorted({0,1,2,3,length//2,max(0,length-1),length,length+1,MASK} | (set(range(4,10)) if sse2 else set())):
            for x,y in [(0,0),(1,MASK),(MASK,1),(MASK,MASK),(1<<63,1<<63),*[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(16)]]:
                data=pack([n,x,y])
                want=(0,pack([n,length,xor_expected(n,x,y)]),b'') if n<=length else (76,b'',b'')
                assert status(new,data)==status(old,data)==want,(length,n,x,y)
                checks+=1
        for k in range(24):
            assert status(new,b'x'*k)==status(old,b'x'*k)==(74,b'',b'');checks+=1
        for flags in (['--no-opt'],['--no-virtual-array'],['--no-init-fold'],['--no-compose'],['--no-reduce'],['--no-reg-direct']):
            a,_=compile_stc(cc,p,src,[*PROFILE,*flags],'a')
            b,log=compile_stc(cc,p,src,[*PROFILE,*flags,opt,XSTATS],'b')
            assert b'V119_XOR sites=0' in log and a.read_bytes()==b.read_bytes(),(flags,log)
            equal+=1
    text=fixture('simd_xor_127')
    for bad in (text.replace('let i=0','let i=1'),text.replace('let j=0','let j=1'),text.replace('j<127','j<126'),text.replace('t^arr[i]','t+arr[i]'),text.replace('write64 t','write64 arr[0]'),text.replace('j*x+y','j*y+x').replace('let i=0','let i=1'),text.replace('let t=7','let t=arr[0]')):
        a,_=compile_stc(cc,p,bad,PROFILE,'a');b,log=compile_stc(cc,p,bad,[*PROFILE,opt,XSTATS],'b')
        assert b'V119_XOR sites=0' in log and a.read_bytes()==b.read_bytes(),(bad,log);equal+=1
    print('V119_SSE2_NATIVE' if sse2 else 'V119_NATIVE',checks,'PASS',equal,'byte_equal',flush=True)

def bench(cc,p):
    rows=[];rng=random.Random(118119)
    for case,name in enumerate(NAMES):
        if not name.startswith('simd_'):continue
        source=fixture(name);src=p/'case.stc';src.write_text(source)
        oracle,_=compile_stc(cc,p,source,['--no-opt'],'oracle')
        bins={};ordinary={};meta={}
        for label,flags in [('v117',PROFILE),('v118',[*PROFILE,OPT]),('v119',[*PROFILE,OPT,XOPT]),('v119_sse2',[*PROFILE,OPT,SOPT])]:
            bins[label],log=compile_stc(cc,p,source,[*flags,'--bench-kernel',STATS,XSTATS],label)
            if label=='v118':
                assert (b'V118_AFFINE sites=1' if '_add_' in name else b'V118_AFFINE sites=0') in log,log
            if label=='v119':
                assert (b'V119_XOR sites=1' if '_xor_' in name else b'V119_XOR sites=0') in log,log
            if label=='v119_sse2':
                assert (b'V119_XOR_SSE2 sites=1' if '_xor_' in name else b'V119_XOR_SSE2 sites=0') in log,log
            ordinary[label],_=compile_stc(cc,p,source,flags,label+'-ordinary')
        if '_xor_' in name:
            assert bins['v117'].read_bytes()==bins['v118'].read_bytes()
            assert ordinary['v117'].read_bytes()==ordinary['v118'].read_bytes()
        if '_add_' in name:
            assert bins['v118'].read_bytes()==bins['v119'].read_bytes()
            assert ordinary['v118'].read_bytes()==ordinary['v119'].read_bytes()
            assert bins['v119'].read_bytes()==bins['v119_sse2'].read_bytes()
            assert ordinary['v119'].read_bytes()==ordinary['v119_sse2'].read_bytes()
        env=dict(os.environ,CASE=str(case))
        for label in RIVALS:
            ex=p/label;out=p/(label+'-ordinary')
            if label=='rustc':
                base=[label,'--edition=2021','-C','opt-level=3','-C','target-cpu=native',V/'reference.rs']
                tc=[*base,'-o',ex];oc=[*base,'--cfg','ordinary','-o',out]
            else:
                base=[label,'-O3','-march=native','-x','c++' if '++' in label else 'c','-std=c++20' if '++' in label else '-std=c17',f'-DCASE={case}',V/'reference.c']
                tc=[*base,'-o',ex];oc=[*base,'-DORDINARY','-o',out]
            compile_one(tc,ex,env);compile_one(oc,out,env);bins[label]=ex;ordinary[label]=out
        for k in bins:meta[k]={'timed_sha256':digest(bins[k]),'ordinary_sha256':digest(ordinary[k]),'ordinary_bytes':ordinary[k].stat().st_size}
        local=random.Random(35035+case);tr,ho,fin=sizes(name)
        for n in (*tr,*ho):words_for(name,n,local)
        inputs=[words_for(name,n,local) for n in fin]
        for v in inputs:
            data=pack(v);want=run(oracle,data,False)
            for k in bins:
                assert run(ordinary[k],data,False)==want;run(bins[k],data,True,want)
        for v in inputs[-3:]:
            data=pack(v);want=run(oracle,data,False);samples={k:[] for k in bins}
            for j in range(106):
                order=list(bins);rng.shuffle(order)
                for k in order:
                    ns=run(bins[k],data,True,want)
                    if j>=5:samples[k].append(ns)
            summary={k:stats(v) for k,v in samples.items()};p50={k:v['median'] for k,v in summary.items()}
            best=min(p50[k] for k in RIVALS)
            row={'case':name,'n':str(v[0]),'input':data.hex(),'checksum':want.hex(),'p50':p50,'stats':summary,'meta':meta,'fivefold':5*p50['v118']<=best,'v119_fivefold':5*p50['v119']<=best,'v119_sse2_fivefold':5*p50['v119_sse2']<=best}
            rows.append(row);print('V118_BENCH',json.dumps({k:v for k,v in row.items() if k not in ('stats','meta')}),flush=True)
    assert len(rows)==24
    (R/'v118_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'bootstrap':os.getenv('CC','gcc'),'host':host(),'source_sha256':digest(E/'firin-native-v116'/'firin_v116.c'),'training_ns':0,'rows':rows},indent=2))
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';subprocess.run([os.getenv('CC','gcc'),*FLAGS,E/'firin-native-v116'/'firin_v116.c','-o',cc],check=True)
        if '--native' in sys.argv:
            native(cc,p);native_xor(cc,p);native_xor(cc,p,sse2=True)
        else:bench(cc,p)
if __name__=='__main__':main()
