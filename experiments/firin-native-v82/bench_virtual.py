"""Same-host raw body, wall and ELF size comparisons for symbolic array memory."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
from test_v82 import build,fixture,oracle,parse,original_fixture,original_oracle
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(82083);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        for kind,count in [(kind,count) for kind in ('compact','v80_exact') for count in (1,8,32,128)]:
            src.write_text((fixture if kind=='compact' else original_fixture)(count));bins={};sizes={};stats={}
            for label,flags in [('legacy',[]),('auto',['--auto-math']),('ssa',['--ssa-memory']),('virtual',['--ssa-virtual','--ssa-virtual-stats'])]:
                for timed in (False,True):
                    ex=p/(label+str(timed));ex.unlink(missing_ok=True)
                    q=subprocess.run([compiler,src,'-o',ex,*flags,*(['--bench-kernel'] if timed else [])],capture_output=True)
                    assert q.returncode==0,q.stderr;bins[label,timed]=ex
                    if timed and label=='virtual':stats= parse(q.stderr)
                    if not timed:sizes[label]=ex.stat().st_size
            for alias in (False,True):
                a=3;b=3 if alias else 7;c,d=[rng.getrandbits(64) for _ in range(2)]
                if kind=='compact':data=struct.pack('<4Q',a,b,c,d);result=oracle(count,a,b,c,d)
                else:
                    words=[20000,a,b,c,d,*[rng.getrandbits(64) for _ in range(3)]]
                    data=struct.pack('<8Q',*words);result=original_oracle(count,*words)
                expected=struct.pack('<Q',result);samples={str(x):[] for x in bins}
                for j in range(105):
                    order=list(bins);rng.shuffle(order)
                    for key in order:
                        start=time.perf_counter_ns();q=subprocess.run([bins[key]],input=data,capture_output=True,timeout=5);elapsed=time.perf_counter_ns()-start
                        assert q.returncode==0 and not q.stderr and q.stdout[:8]==expected and len(q.stdout)==(16 if key[1] else 8),(count,alias,key,q)
                        if j>=4:samples[str(key)].append(struct.unpack_from('<Q',q.stdout,8)[0] if key[1] else elapsed)
                med={x:statistics.median(v) for x,v in samples.items()}
                rows.append({'kind':kind,'count':count,'alias':alias,'median_ns':med,'bytes':sizes,'stats':stats,'raw_ns':samples,'guard':med["('virtual', True)"]<=med["('ssa', True)"]*1.05+50})
    info=pathlib.Path('/proc/cpuinfo').read_text().splitlines()
    report={'head':os.getenv('EXPECTED','local'),'cpu':next(x.split(':',1)[1].strip() for x in info if x.startswith('model name')),'samples':101,'rows':rows,'all_guards':all(x['guard'] for x in rows)}
    (R/'virtual_report.json').write_text(json.dumps(report,indent=2))
    print('V82_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()
