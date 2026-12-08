"""Same-host V101 vs V102 and all five equivalent V100 rivals."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
from test_v102 import build,fixture,FLAGS
from fixtures import NAMES,words_for
R=pathlib.Path(__file__).resolve().parent
REF=R.parent/'firin-native-v100'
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
                        cmd=[old if label=='old' else cc,src,'-o',ex,'--recurrence-v101' if label=='old' else '--phase-v102','--phase-v102-stats'] if label=='new' else [old,src,'-o',ex,'--recurrence-v101']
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
                rows.append(row);print('V102_BENCH',json.dumps({k:v for k,v in row.items() if k not in ('raw','meta')}),flush=True)
    (R/'bench_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'cpuinfo':pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0],'rows':rows},indent=2))
if __name__=='__main__':main()
