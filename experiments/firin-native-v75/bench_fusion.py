"""Independent raw timing and ELF sizes for affine expression chains."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile
from test_v75 import build,CASES,MASK
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(75076);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';src=p/'case.stc';build(compiler)
        for expr,calc in CASES:
            source='let n=input64\nlet x=input64\nlet y=input64\nlet i=0\nwhile i<n\nset x='+expr+'\nset i=i+1\nend\nwrite64 x\nexit 0\n'
            src.write_text(source);bins={};sizes={}
            for label,flags in [('legacy',[]),('fusion',['--affine-fusion'])]:
                ex=p/label;ex.unlink(missing_ok=True)
                q=subprocess.run([compiler,src,'-o',ex,'--bench-kernel',*flags],capture_output=True)
                assert q.returncode==0,(q.stderr,source)
                bins[label]=ex;sizes[label]=ex.stat().st_size
            different=bins['legacy'].read_bytes()!=bins['fusion'].read_bytes()
            for count in (0,1,127,20000,32749):
                x,y=rng.getrandbits(64),rng.getrandbits(64);data=struct.pack('<3Q',count,x,y)
                for _ in range(count):x=calc(x,y)&MASK
                expected=struct.pack('<Q',x);samples={x:[] for x in bins}
                for j in range(105):
                    order=list(bins);rng.shuffle(order)
                    for label in order:
                        q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=5)
                        assert q.returncode==0 and not q.stderr and len(q.stdout)==16 and q.stdout[:8]==expected,(expr,count,label,q)
                        if j>=4:samples[label].append(struct.unpack_from('<Q',q.stdout,8)[0])
                med={x:statistics.median(v) for x,v in samples.items()}
                rows.append({'expr':expr,'count':count,'changed':different,'median_ns':med,'bytes':sizes,'raw_ns':samples,'guard':med['fusion']<=med['legacy']*1.05+50})
    info=pathlib.Path('/proc/cpuinfo').read_text().splitlines()
    report={'head':os.getenv('EXPECTED','local'),'bootstrap':os.getenv('CC','gcc'),'cpu':next(x.split(':',1)[1].strip() for x in info if x.startswith('model name')),'samples':101,'rows':rows,'all_guards':all(x['guard'] for x in rows)}
    (R/'fusion_report.json').write_text(json.dumps(report,indent=2))
    print('V75_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()
