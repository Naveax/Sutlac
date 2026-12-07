"""Explicit target policy ablation; no vendor-only auto-selection."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile
from test_v58 import build,MASK,FACTORS,POLICIES
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(58059)
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        for factor in FACTORS:
            src.write_text(f'let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=(t^a)*{factor}+i\nset i=i+1\nend\nwrite64 t\nexit 0\n')
            bins={}
            for policy in POLICIES:
                ex=p/policy;ex.unlink(missing_ok=True)
                subprocess.run([c,src,'-o',ex,'--bench-kernel','--mul-policy='+policy],check=True);bins[policy]=ex
            for count in (127,20000,32749):
                key=rng.getrandbits(64)|1;t=7
                for i in range(count):t=((t^key)*factor+i)&MASK
                data=struct.pack('<QQ',count,key);expected=struct.pack('<Q',t)
                samples={x:[] for x in bins}
                for j in range(105):
                    order=list(bins);rng.shuffle(order)
                    for policy in order:
                        q=subprocess.run([bins[policy]],input=data,capture_output=True,timeout=5)
                        assert q.returncode==0 and not q.stderr and len(q.stdout)==16 and q.stdout[:8]==expected,(factor,count,policy,q)
                        if j>=4:samples[policy].append(struct.unpack_from('<Q',q.stdout,8)[0])
                med={x:statistics.median(v) for x,v in samples.items()}
                rows.append({'factor':factor,'count':count,'median_ns':med,'raw_ns':samples})
    # Per-factor selection uses the first two sizes only, third is held out.
    picks={}
    for factor in FACTORS:
        a,b,c=[x['median_ns'] for x in rows if x['factor']==factor]
        eligible=[x for x in POLICIES[1:] if all(z[x]<=z['legacy']*.95 and z['legacy']-z[x]>=50 for z in (a,b))]
        selected=min(eligible,key=lambda x:sum(z[x]/z['legacy'] for z in (a,b))) if eligible else 'legacy'
        approved=selected if c[selected]<=c['legacy']*.95 and c['legacy']-c[selected]>=50 else 'legacy'
        picks[str(factor)]={'selected':selected,'approved':approved}
    cpuinfo=pathlib.Path('/proc/cpuinfo').read_text().splitlines()
    report={'head':os.getenv('EXPECTED','local'),'bootstrap':os.getenv('CC','gcc'),'cpu':next(x.split(':',1)[1].strip() for x in cpuinfo if x.startswith('model name')),'vendor':next(x.split(':',1)[1].strip() for x in cpuinfo if x.startswith('vendor_id')),'samples':101,'picks':picks,'rows':rows}
    (R/'policy_report.json').write_text(json.dumps(report,indent=2))
    print('V58_BENCH '+json.dumps({**report,'rows':[{k:v for k,v in x.items() if k!='raw_ns'} for x in rows]}))
if __name__=='__main__':main()
