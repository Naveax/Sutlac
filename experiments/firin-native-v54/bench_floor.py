"""Same-host crossover measurement, exact independent floor-sum checks."""
import hashlib,json,os,pathlib,random,statistics,struct,subprocess,tempfile
from test_v54 import BASE,BODY,SUFFIX,MASK,xor_sum,build
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(54055)
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc';src.write_text(BASE+BODY+'write64 s\nexit 0\n')
        bins={}
        for name,flags in [('floor',[]),('simd',['--no-pair-floor']),('scalar',['--no-pair-floor','--no-pair-simd'])]:
            exe=p/name;subprocess.run([c,src,'-o',exe,'--bench-kernel',*flags],check=True);bins[name]=exe
        for stride in (22,0x9e3779b97f4a7c15,MASK-2):
            for count in (20000,1048575,1048576,4194304,16777216):
                a,b,c0=[rng.getrandbits(64) for _ in range(3)];d=(stride-b)&MASK
                data=struct.pack('<8Q',count,a,b,c0,d,0,0,0)
                expected=struct.pack('<Q',xor_sum(count,(a*b+c0*d)&MASK,stride))
                samples={name:[] for name in bins}
                for i in range(34):
                    order=list(bins);rng.shuffle(order)
                    for name in order:
                        q=subprocess.run([bins[name]],input=data,capture_output=True,timeout=10)
                        assert q.returncode==0 and len(q.stdout)==16 and q.stdout[:8]==expected,(stride,count,name,q)
                        if i>=3:samples[name].append(struct.unpack_from('<Q',q.stdout,8)[0])
                rows.append({'stride':stride,'count':count,'medians_ns':{name:statistics.median(v) for name,v in samples.items()},'raw_ns':samples})
    report={'head':os.getenv('EXPECTED','local'),'source_sha256':hashlib.sha256((R/'firin_v54.c').read_bytes()).hexdigest(),'cpu':next(x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'samples':31,'rows':rows}
    (R/'floor_report.json').write_text(json.dumps(report,indent=2))
    print('V54_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()
