"""V107 native launch and Python pipe wall comparisons; no timer substitution."""
import json,os,pathlib,random,statistics,subprocess,tempfile,time
from test_v107 import build,cases,pack,FLAGS
R=pathlib.Path(__file__).resolve().parent
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(107108);rows=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';launch=p/'launch';build(cc);build(old,True)
        subprocess.run([os.getenv('CC','cc'),*FLAGS,R/'launch.c','-o',launch],check=True)
        src=p/'case.stc';inp=p/'input'
        for name in ('empty','constant','literals','echo','add','mul','multi','depth4','many','mutations','fallback_loop'):
            text,argc,oracle=cases()[name];src.write_text(text);bins={};meta={};commands={}
            for label,compiler,flags in [('default',old,[]),('micro',old,['--micro-start']),('auto',old,['--adaptive-v106']),('startup',cc,['--adaptive-v106','--startup-v107','--startup-v107-stats'])]:
                ex=p/label;bins[label]=ex;commands[label]=[compiler,src,'-o',ex,*flags]
            ct={k:[] for k in bins}
            for _ in range(5):
                order=list(bins);rng.shuffle(order)
                for k in order:
                    bins[k].unlink(missing_ok=True);start=time.perf_counter_ns();q=subprocess.run(commands[k],capture_output=True,check=True);ct[k].append(time.perf_counter_ns()-start)
                    meta[k]={'bytes':bins[k].stat().st_size,'compile_ns':ct[k],'stats':q.stderr.decode().strip()}
            for _ in range(3):
                v=[rng.getrandbits(64) for _ in range(argc)];status,words=oracle(v);assert status==0
                data=pack(v);inp.write_bytes(data);expected=pack(words)
                pipe={k:[] for k in bins};native={k:[] for k in bins};keys=list(bins)
                for j in range(36):
                    order=keys[:];rng.shuffle(order)
                    for k in order:
                        start=time.perf_counter_ns();q=subprocess.run([bins[k]],input=data,capture_output=True,timeout=5);elapsed=time.perf_counter_ns()-start
                        assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(name,k,q)
                        if j>=5:pipe[k].append(elapsed)
                q=subprocess.run([launch,inp,*bins.values()],capture_output=True,check=True,timeout=120,text=True)
                for line in q.stdout.splitlines():
                    i,elapsed=map(int,line.split());native[keys[i]].append(elapsed)
                assert all(len(x)==101 for x in native.values())
                row={'case':name,'input':data.hex(),'meta':meta,'pipe_p50':{k:statistics.median(v) for k,v in pipe.items()},'native_p50':{k:statistics.median(v) for k,v in native.items()},'pipe_raw':pipe,'native_raw':native}
                rows.append(row);print('V107_BENCH',json.dumps({k:v for k,v in row.items() if not k.endswith('_raw')}),flush=True)
    (R/'bench_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'cpuinfo':pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0],'rows':rows},indent=2))
if __name__=='__main__':main()
