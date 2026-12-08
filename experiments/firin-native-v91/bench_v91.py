"""Same-host V89 SSA versus V91 allocation only. No rival acceptance."""
import json,os,pathlib,random,re,statistics,struct,subprocess,tempfile,time
from test_v91 import build,fixture,words_for
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(91092);rows=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc'
        for name in ('ssa_dag_8','ssa_dag_32','ssa_dag_128','ssa_seq_8','ssa_seq_32','ssa_seq_128','ssa_mem_8','ssa_mem_32','ssa_mem_128','identity_mutation'):
            src.write_text(fixture(name));opts=['--ssa-memory'] if 'mem' in name else []
            bins={};meta={}
            for label,flags in [('v89',['--ssa-native']),('v91',['--alloc-v91','--alloc-v91-stats'])]:
                for domain in ('raw','process'):
                    ex=p/(label+domain);ex.unlink(missing_ok=True)
                    q=subprocess.run([cc,src,'-o',ex,*opts,*flags,*(['--bench-kernel'] if domain=='raw' else [])],capture_output=True,check=True)
                    raw=ex.read_bytes();meta[label+domain]={'size':len(raw),'frame_bytes':int.from_bytes(raw[179:183],'little') if raw[176:179]==b'\x48\x81\xec' else None,'stats':q.stderr.decode().strip()}
                    bins[label,domain]=ex
            for j in range(3):
                data=struct.pack('<'+'Q'*(8 if name.startswith('ssa_') else 3),*words_for(name,rng.getrandbits(64),rng))
                ref=subprocess.run([bins['v89','process']],input=data,capture_output=True,check=True).stdout
                vals={a+b:[] for a,b in bins}
                for i in range(56):
                    order=list(bins);rng.shuffle(order)
                    for label,domain in order:
                        start=time.perf_counter_ns();q=subprocess.run([bins[label,domain]],input=data,capture_output=True,timeout=5);ns=time.perf_counter_ns()-start
                        assert (q.returncode,q.stdout[:8],q.stderr,len(q.stdout))==(0,ref,b'',16 if domain=='raw' else 8),(name,q)
                        if i>=5:vals[label+domain].append(struct.unpack_from('<Q',q.stdout,8)[0] if domain=='raw' else ns)
                row={'case':name,'input':data.hex(),'meta':meta,'p50':{k:statistics.median(v) for k,v in vals.items()},'raw':vals}
                rows.append(row);print('V91_BENCH',json.dumps({k:v for k,v in row.items() if k!='raw'}),flush=True)
    (R/'bench_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'cpuinfo':pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0],'rows':rows},indent=2))
if __name__=='__main__':main()
