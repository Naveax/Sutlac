"""Same-host V109/V111 and strong matrix reference rivals. Retain raw samples."""
import json,os,pathlib,random,statistics,subprocess,sys,tempfile,time
from test_v113 import build,pack,powers,oracle,gf2_source,MASK,FLAGS
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v110'))
from gf2_bench import matrices,references
from final_bench import stats,compile_one
from support import run,host,digest
from goal import RIVALS
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(111112);f,b=matrices();rows=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);cp,rp=references(p,f,b)
        src=p/'case.stc';src.write_text(gf2_source(False));bins={};meta={};commands={};env=dict(os.environ)
        for label in ('v109','window2','window4','pclmul','adaptive',*RIVALS):
            ex=p/label
            if label in ('v109','window2','window4','pclmul','adaptive'):
                flag='--auto-v109' if label=='v109' else '--gf2-pclmul-v112' if label=='pclmul' else '--gf2-adaptive-v113' if label=='adaptive' else f'--gf2-window-v111={label[-1]}'
                base=[old if label!='adaptive' else cc,src,'-o',ex,flag,'--bench-kernel']
            elif label=='rustc':
                base=[label,'--edition=2021','-C','opt-level=3','-C','target-cpu=native',rp,'-o',ex]
            else:
                base=[label,'-O3','-march=native','-x','c++' if '++' in label else 'c','-std=c++20' if '++' in label else '-std=c17',cp,'-o',ex]
            commands[label]=base;bins[label]=ex
        ct={k:[] for k in bins}
        for _ in range(5):
            order=list(bins);rng.shuffle(order)
            for k in order:ct[k].append(compile_one(commands[k],bins[k],env))
        for k in bins:meta[k]={'bytes':bins[k].stat().st_size,'sha256':digest(bins[k]),'compile_ns':stats(ct[k])}
        for n in (0,1,8,256,257,1024,32749,1<<20,1<<40,1<<63,(1<<63)|7,MASK^(1<<63),0x5555555555555555,0xf0f0f0f0f0f0f0f0,0xfffff11111111111,0x00000eeeeeeeeeee,0xeeeeeeeeeee00000,0x11111111111fffff,MASK-33,MASK-1,MASK):
            x=rng.getrandbits(64);data=pack((n,0,x));expected=pack((oracle(f,n,x),));vals={k:[] for k in bins}
            for j in range(106):
                order=list(bins);rng.shuffle(order)
                for k in order:
                    v=run(bins[k],data,True,expected)
                    if j>=5:vals[k].append(v)
            row={'n':str(n),'input':data.hex(),'p50':{k:statistics.median(v) for k,v in vals.items()},'raw':vals}
            rows.append(row);print('V113_BENCH',json.dumps({k:v for k,v in row.items() if k!='raw'}),flush=True)
        print('V113_META',json.dumps(meta),flush=True)
    (R/'bench_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'host':host(),'meta':meta,'rows':rows},indent=2))
if __name__=='__main__':main()
