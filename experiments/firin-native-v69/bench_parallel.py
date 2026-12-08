"""Same-host opt-in parallel LEA versus legacy IMUL, independent held-out size."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile
from test_v69 import build,FACTORS,loop,oracle
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(69070);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        for m in FACTORS:
            src.write_text(loop(m));bins={};sizes={}
            for label,opts in [('legacy',[]),('parallel',['--super-parallel'])]:
                ex=p/label;ex.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',ex,'--bench-kernel',*opts],capture_output=True)
                assert q.returncode==0,q.stderr
                bins[label]=ex;sizes[label]=ex.stat().st_size
            assert bins['legacy'].read_bytes()!=bins['parallel'].read_bytes(),m
            for count in (127,20000,32749):
                key=rng.getrandbits(64);data=struct.pack('<QQ',count,key);expected=struct.pack('<Q',oracle(count,key,m))
                samples={x:[] for x in bins}
                for j in range(105):
                    order=list(bins);rng.shuffle(order)
                    for label in order:
                        q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=5)
                        assert q.returncode==0 and not q.stderr and len(q.stdout)==16 and q.stdout[:8]==expected,(m,count,label,q)
                        if j>=4:samples[label].append(struct.unpack_from('<Q',q.stdout,8)[0])
                med={x:statistics.median(v) for x,v in samples.items()}
                rows.append({'factor':m,'count':count,'bytes':sizes,'median_ns':med,'raw_ns':samples,'guard':med['parallel']<=med['legacy']*1.05+50,'gain':med['parallel']<=med['legacy']*.95 and med['legacy']-med['parallel']>=50})
    approved=[m for m in FACTORS if all(x['gain'] for x in rows if x['factor']==m)]
    report={'head':os.getenv('EXPECTED','local'),'bootstrap':os.getenv('CC','gcc'),'cpu':next(x.split(':',1)[1].strip() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),'samples':101,'approved':approved,'rows':rows,'all_guards':all(x['guard'] for x in rows)}
    (R/'parallel_report.json').write_text(json.dumps(report,indent=2))
    print('V69_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()
