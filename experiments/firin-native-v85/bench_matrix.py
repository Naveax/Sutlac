"""V85 fixed-dimension time jump, full range and raw body measurements."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile
from test_v85 import build,fixture,oracle,parse,CASES,MASK
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(85086);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        for kind in CASES:
            src.write_text(fixture(kind,False));bins={};sizes={};stats={}
            for label,flags in [('legacy',[]),('matrix',['--matrix-jump','--matrix-stats'])]:
                ex=p/label;ex.unlink(missing_ok=True)
                q=subprocess.run([compiler,src,'-o',ex,'--bench-kernel',*flags],capture_output=True)
                assert q.returncode==0,(kind,q.stderr);bins[label]=ex;sizes[label]=ex.stat().st_size
                if label=='matrix':stats=parse(q.stderr)
            for count in (0,1,7,127,20000,1048576,MASK):
                a,b,c=[rng.getrandbits(64) for _ in range(3)];data=struct.pack('<5Q',count,0,a,b,c)
                expected=struct.pack('<Q',oracle(kind,count,0,a,b,c)[0])
                labels=list(bins) if count!=MASK else ['matrix'];samples={x:[] for x in labels}
                for j in range(105):
                    order=labels[:];rng.shuffle(order)
                    for label in order:
                        q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=5)
                        assert q.returncode==0 and not q.stderr and len(q.stdout)==16 and q.stdout[:8]==expected,(kind,count,label,q)
                        if j>=4:samples[label].append(struct.unpack_from('<Q',q.stdout,8)[0])
                med={x:statistics.median(v) for x,v in samples.items()}
                rows.append({'kind':kind,'count':str(count),'median_ns':med,'bytes':sizes,'stats':stats,'raw_ns':samples,'guard':('legacy' not in med or med['matrix']<=med['legacy']*1.05+50)})
    info=pathlib.Path('/proc/cpuinfo').read_text().splitlines()
    report={'head':os.getenv('EXPECTED','local'),'cpu':next(x.split(':',1)[1].strip() for x in info if x.startswith('model name')),'samples':101,'rows':rows,'all_guards':all(x['guard'] for x in rows)}
    (R/'matrix_report.json').write_text(json.dumps(report,indent=2))
    print('V85_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()
