"""Fused dual reductions, full body includes initializer and final xor."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
from test_v94 import build,fixture,oracle,FLAGS
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(94095);rows=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc'
        for same in (True,False):
            for adjacent in (True,False):
                length=2048;ops='+^';src.write_text(fixture(length,ops,same,adjacent,False,True));bins={};meta={}
                for label,flags in [('old',['--simd-v93']),('new',['--fuse-v94']),('sse',['--fuse-v94','--sse2']),('avx',['--fuse-v94','--avx2']),('scalar',['--no-vector'])]:
                    for domain in ('raw','wall'):
                        ex=p/(label+domain);ex.unlink(missing_ok=True)
                        q=subprocess.run([cc,src,'-o',ex,*FLAGS,*flags,'--fuse-v94-stats',*(['--bench-kernel'] if domain=='raw' else [])],capture_output=True,check=True)
                        if label in ('new','sse','avx'):assert b'V94_FUSE' in q.stderr,q.stderr
                        meta[label+domain]={'bytes':ex.stat().st_size,'stats':q.stderr.decode().strip()};bins[label,domain]=ex
                for trips in (0,1,7,16,31,64,127,511,1023,2047,2048):
                    v=(trips,0,rng.getrandbits(64),rng.getrandbits(64));data=struct.pack('<4Q',*v);expected=oracle(length,ops,same,adjacent,False,v,True)[1]
                    vals={a+b:[] for a,b in bins}
                    for i in range(36):
                        order=list(bins);rng.shuffle(order)
                        for label,domain in order:
                            start=time.perf_counter_ns();q=subprocess.run([bins[label,domain]],input=data,capture_output=True,timeout=5);ns=time.perf_counter_ns()-start
                            assert (q.returncode,q.stdout[:8],q.stderr,len(q.stdout))==(0,expected,b'',16 if domain=='raw' else 8),(same,adjacent,trips,label,q)
                            if i>=5:vals[label+domain].append(struct.unpack_from('<Q',q.stdout,8)[0] if domain=='raw' else ns)
                    row={'same':same,'adjacent':adjacent,'trips':trips,'input':data.hex(),'meta':meta,'p50':{k:statistics.median(v) for k,v in vals.items()},'raw':vals}
                    rows.append(row);print('V94_BENCH',json.dumps({k:v for k,v in row.items() if k not in ('raw','meta')}),flush=True)
    (R/'bench_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'cpuinfo':pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0],'rows':rows},indent=2))
if __name__=='__main__':main()
