"""Same-host V105 vs V106 and all five equivalent V100 rivals."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
from test_v106 import build,fixture,FLAGS
from fixtures import NAMES,words_for
R=pathlib.Path(__file__).resolve().parent
REF=R.parent/'firin-native-v100'
def portfolio():
    from test_v106 import source,oracle,MASK
    rng=random.Random(106107);rows=[]
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc'
        # single executable source has three outputs; raw timer ABI only
        # supports one final output. Preserve t, remove final b/i writes.
        for mult in (2,19,MASK,(1<<32)+1,(1<<63)+1,0x123456789abcdef):
            for zero in (False,True):
                text=source(8,mult,7,zero).replace('write64 b\nwrite64 i\n','')
                src.write_text(text);bins={};meta={}
                for label,flags in [('scalar',['--chain-v103']),('full',['--power-v104']),('compressed',['--compress-v105']),('adaptive',['--adaptive-v106','--adaptive-v106-stats'])]:
                    ex=p/label;ex.unlink(missing_ok=True)
                    q=subprocess.run([cc,src,'-o',ex,*flags,'--bench-kernel'],capture_output=True)
                    assert q.returncode==0,(mult,zero,label,q.stderr)
                    bins[label]=ex;meta[label]={'bytes':ex.stat().st_size,'stats':q.stderr.decode().strip()}
                for n in (1,127,32749,1<<40,MASK):
                    v=(n,3,rng.getrandbits(64),rng.getrandbits(64),0)
                    data=struct.pack('<5Q',*v);expected=oracle(8,mult,7,zero,v)[:8]
                    vals={k:[] for k in bins}
                    for j in range(36):
                        order=list(bins);rng.shuffle(order)
                        for label in order:
                            q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=5)
                            assert (q.returncode,q.stdout[:8],q.stderr,len(q.stdout))==(0,expected,b'',16),(mult,zero,n,label,q)
                            if j>=5:vals[label].append(int.from_bytes(q.stdout[8:16],'little'))
                    row={'mult':mult,'zero':zero,'n':n,'meta':meta,'p50':{k:statistics.median(v) for k,v in vals.items()},'raw':vals}
                    rows.append(row);print('V106_PORTFOLIO',json.dumps({k:v for k,v in row.items() if k!='raw'}),flush=True)
    return rows

def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(101102);rows=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc'
        for name in ('coupled_compact','cfg_loop','cfg_backedge','fib_compact'):
            src.write_text(fixture(name));bins={};meta={};env=dict(os.environ,CASE=str(NAMES.index(name)))
            for label in ('old','new','gcc','clang','g++','clang++','rustc'):
                for domain in ('raw','wall'):
                    ex=p/(label+domain);times=[]
                    if label in ('old','new'):
                        cmd=[old if label=='old' else cc,src,'-o',ex,'--compress-v105' if label=='old' else '--adaptive-v106','--adaptive-v106-stats'] if label=='new' else [old,src,'-o',ex,'--compress-v105']
                        if domain=='raw':cmd+=['--bench-kernel']
                    elif label=='rustc':
                        cmd=[label,'--edition=2021','-C','opt-level=3','-C','target-cpu=native',REF/'reference.rs','-o',ex]+(['--cfg','ordinary'] if domain=='wall' else [])
                    else:
                        cmd=[label,'-O3','-march=native','-x','c++' if '++' in label else 'c','-std=c++20' if '++' in label else '-std=c17',f'-DCASE={NAMES.index(name)}',REF/'reference.c','-o',ex]+(['-DORDINARY'] if domain=='wall' else [])
                    for _ in range(5):
                        ex.unlink(missing_ok=True);start=time.perf_counter_ns();q=subprocess.run(cmd,env=env,capture_output=True,check=True,timeout=120);times.append(time.perf_counter_ns()-start)
                    meta[label+domain]={'bytes':ex.stat().st_size,'compile_ns':times,'stats':q.stderr.decode().strip()};bins[label,domain]=ex
            ns=(0,1,7,8,9,127,1024,32749) if name.startswith('cfg') else (0,1,7,8,9,127,1024,1048576)
            for n in ns:
                v=words_for(name,n,rng);data=struct.pack('<'+'Q'*len(v),*v);expected=subprocess.run([bins['old','wall']],input=data,capture_output=True,check=True,timeout=10).stdout
                vals={a+b:[] for a,b in bins}
                for j in range(36):
                    order=list(bins);rng.shuffle(order)
                    for label,domain in order:
                        start=time.perf_counter_ns();q=subprocess.run([bins[label,domain]],input=data,capture_output=True,timeout=10);elapsed=time.perf_counter_ns()-start
                        assert (q.returncode,q.stdout[:8],q.stderr,len(q.stdout))==(0,expected,b'',16 if domain=='raw' else 8),(name,n,label,q)
                        if j>=5:vals[label+domain].append(int.from_bytes(q.stdout[8:16],'little') if domain=='raw' else elapsed)
                row={'case':name,'n':n,'input':data.hex(),'meta':meta,'p50':{k:statistics.median(v) for k,v in vals.items()},'raw':vals}
                rows.append(row);print('V106_BENCH',json.dumps({k:v for k,v in row.items() if k!='raw'}),flush=True)
    (R/'bench_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'cpuinfo':pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0],'rows':rows,'portfolio':portfolio()},indent=2))
if __name__=='__main__':main()
