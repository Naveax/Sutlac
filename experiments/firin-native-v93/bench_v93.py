"""V93 raw/process full-program workload; includes non-affine array initialization."""
import json,os,pathlib,random,statistics,struct,subprocess,tempfile,time
from test_v93 import build,fixture,oracle,FLAGS
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(93094);rows=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc'
        for op in ('+','^'):
            length=4096;src.write_text(fixture(length,op));bins={};meta={}
            modes=[('old',[]),('scalar',['--no-vector']),('v93',['--simd-v93']),('sse2',['--simd-v93','--sse2']),('avx2',['--simd-v93','--avx2']),('low',['--simd-v93','--v93-sse2-min=2','--v93-avx2-min=4','--v93-avx512-min=8'])]
            for label,flags in modes:
                for domain in ('raw','wall'):
                    ex=p/(label+domain);ex.unlink(missing_ok=True)
                    q=subprocess.run([cc,src,'-o',ex,*FLAGS,*flags,'--simd-v93-stats',*(['--bench-kernel'] if domain=='raw' else [])],capture_output=True,check=True)
                    meta[label+domain]={'bytes':ex.stat().st_size,'stats':q.stderr.decode().strip()}
                    bins[label,domain]=ex
            for trips in (0,1,4,7,8,15,16,31,32,63,64,127,511,1023,2047,4095,4096):
                v=(trips,0,rng.getrandbits(64),rng.getrandbits(64));data=struct.pack('<4Q',*v);expected=oracle(length,op,v)[1]
                vals={a+b:[] for a,b in bins}
                for i in range(36):
                    order=list(bins);rng.shuffle(order)
                    for label,domain in order:
                        start=time.perf_counter_ns();q=subprocess.run([bins[label,domain]],input=data,capture_output=True,timeout=5);elapsed=time.perf_counter_ns()-start
                        assert (q.returncode,q.stdout[:8],q.stderr,len(q.stdout))==(0,expected,b'',16 if domain=='raw' else 8),(op,trips,q)
                        if i>=5:vals[label+domain].append(struct.unpack_from('<Q',q.stdout,8)[0] if domain=='raw' else elapsed)
                row={'op':op,'trips':trips,'input':data.hex(),'meta':meta,'p50':{k:statistics.median(v) for k,v in vals.items()},'raw':vals}
                rows.append(row);print('V93_BENCH',json.dumps({k:v for k,v in row.items() if k not in ('raw','meta')}),flush=True)
    (R/'bench_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'cpuinfo':pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0],'rows':rows},indent=2))
if __name__=='__main__':main()
