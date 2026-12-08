"""V109 same-host old V99, explicit V106/V107 and unified portfolio.
Raw retained samples; GF2 comparison is against V108 (not slow scalar)."""
import json,os,pathlib,random,statistics,subprocess,tempfile,time
from test_v109 import build,fixture,words_for,pack,gf2_source,powers,oracle,MASK
R=pathlib.Path(__file__).resolve().parent
CASES=('constant','register','lea17','affine_sum','affine_multi','ssa_dag_128','ssa_seq_128','ssa_mem_128','identity_factor','identity_mutation','simd_add_4096','simd_xor_4096','fib_compact','coupled_compact','dual_same','dual_different','dual_adjacent','cfg_loop','cfg_backedge','ipa_projection')
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(109110);rows=[];pows=powers()
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc'
        for name in (*CASES,'gf2'):
            gf=name=='gf2';src.write_text(gf2_source(False) if gf else fixture(name));bins={};meta={};commands={}
            modes=[('old',old,['--gf2-v108'] if gf else ['--auto-v99']),('explicit',old,['--gf2-v108'] if gf else ['--adaptive-v106','--startup-v107']),('new',cc,['--auto-v109','--auto-v109-stats'])]
            for label,compiler,flags in modes:
                for domain in ('raw','wall'):
                    ex=p/(label+domain);bins[label,domain]=ex
                    commands[label,domain]=[compiler,src,'-o',ex,*flags,*(['--bench-kernel'] if domain=='raw' else [])]
            ct={k:[] for k in bins}
            for _ in range(5):
                order=list(bins);rng.shuffle(order)
                for k in order:
                    ex=bins[k];ex.unlink(missing_ok=True);start=time.perf_counter_ns()
                    q=subprocess.run(commands[k],capture_output=True,timeout=60)
                    assert q.returncode==0,(name,k,q.stderr)
                    ct[k].append(time.perf_counter_ns()-start)
                    meta[''.join(k)]={'bytes':ex.stat().st_size,'compile_ns':ct[k],'stats':q.stderr.decode().strip()}
            if gf:ns=(0,1,8,256,257,1024,32749,1<<20,1<<40,1<<63,(1<<63)|7,MASK^(1<<63),MASK-33,MASK-1,MASK)
            elif name in ('fib_compact','coupled_compact'):ns=(1,9,127,1048576)
            elif name.startswith('cfg_'):ns=(1,9,127,32749)
            elif name.startswith('dual_') or name.startswith('simd_'):ns=(1,127,1024,2048)
            else:ns=(1,7,127,1024)
            for n in ns:
                if gf:
                    x=rng.getrandbits(64);data=pack((n,0,x));expected=pack((oracle(pows,n,x),))
                else:
                    data=pack(words_for(name,n,rng));q=subprocess.run([bins['old','wall']],input=data,capture_output=True,timeout=10)
                    assert q.returncode==0 and len(q.stdout)==8 and not q.stderr,(name,n,q)
                    expected=q.stdout
                vals={''.join(k):[] for k in bins}
                for j in range(36):
                    order=list(bins);rng.shuffle(order)
                    for label,domain in order:
                        start=time.perf_counter_ns();q=subprocess.run([bins[label,domain]],input=data,capture_output=True,timeout=10);elapsed=time.perf_counter_ns()-start
                        assert (q.returncode,q.stdout[:8],q.stderr,len(q.stdout))==(0,expected,b'',16 if domain=='raw' else 8),(name,n,label,q)
                        if j>=5:vals[label+domain].append(int.from_bytes(q.stdout[8:16],'little') if domain=='raw' else elapsed)
                row={'case':name,'n':str(n),'input':data.hex(),'meta':meta,'p50':{k:statistics.median(v) for k,v in vals.items()},'raw':vals}
                rows.append(row);print('V109_BENCH',json.dumps({k:v for k,v in row.items() if k!='raw'}),flush=True)
    (R/'bench_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'cpuinfo':pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0],'rows':rows},indent=2))
if __name__=='__main__':main()
