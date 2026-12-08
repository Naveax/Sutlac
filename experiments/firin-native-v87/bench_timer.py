"""Three independent timing domains. Raw samples retained; no calibration subtraction."""
import json,math,os,pathlib,random,statistics,struct,subprocess,tempfile,time,sys
from test_v87 import build,selected,flags
R=pathlib.Path(__file__).resolve().parent
V80=R.parent/'firin-native-v80'
sys.path.insert(0,str(V80))
from fixtures import NAMES,fixture,words_for
from support import digest,host
CASES=('empty','ssa_dag_128','ssa_seq_128','ssa_mem_128','identity_mutation','identity_square','affine_sum','affine_bias','mod_runtime_small','mod_const_3','simd_add_2048','simd_xor_2048')
RIVALS=('gcc','clang','g++','clang++','rustc')
def stats(v):
    s=sorted(v);m=statistics.median(s)
    return {'p50':m,'p95':s[math.ceil(.95*len(s))-1],'p99':s[math.ceil(.99*len(s))-1],'mad':statistics.median(abs(x-m) for x in s),'raw':v}
def reference_sources(p):
    c=(V80/'reference.c').read_text();rs=(V80/'reference.rs').read_text()
    c=c.replace('static U stamp(void){','#ifdef TSC\nstatic unsigned start_aux;\nstatic U stamp(void){\n    unsigned lo,hi,aux;__asm__ volatile("mfence; rdtscp; lfence" : "=a"(lo),"=d"(hi),"=c"(aux) : : "memory");\n    static int started; if(started&&aux!=start_aux)exit(77);start_aux=aux;started=1;\n    return ((U)hi<<32)|lo;\n}\n#else\nstatic U stamp(void){',1)
    c=c.replace('static U prefix_xor(U x)', '#endif\nstatic U prefix_xor(U x)',1)
    rs=rs.replace('fn stamp()->u64{','#[cfg(tsc)]\nstatic mut START_AUX:Option<u32>=None;\n#[cfg(tsc)]\nfn stamp()->u64{\n    let (lo,hi,aux):(u32,u32,u32);\n    unsafe{core::arch::asm!("mfence","rdtscp","lfence",out("eax")lo,out("edx")hi,out("ecx")aux,options(nostack));\n    if let Some(previous)=START_AUX{if previous!=aux{std::process::exit(77);}} START_AUX=Some(aux);}\n    ((hi as u64)<<32)|(lo as u64)\n}\n#[cfg(not(tsc))]\nfn stamp()->u64{',1)
    assert '#ifdef TSC' in c and '#[cfg(tsc)]' in rs
    cp=p/'ref.c';rp=p/'ref.rs';cp.write_text(c);rp.write_text(rs)
    return cp,rp
def calibrate(p):
    src=p/'calibration.c';ex=p/'calibration'
    src.write_text('''#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <time.h>
static uint64_t stamp(void){unsigned a,d,c;__asm__ volatile("mfence; rdtscp; lfence":"=a"(a),"=d"(d),"=c"(c)::"memory");return ((uint64_t)d<<32)|a;}
static uint64_t ns(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))return 0;return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
int main(void){for(int i=0;i<5;i++){uint64_t a=ns(),b=stamp();struct timespec t={0,100000000};nanosleep(&t,0);uint64_t c=stamp(),d=ns();printf("%llu %llu\\n",(unsigned long long)(c-b),(unsigned long long)(d-a));}return 0;}
''')
    subprocess.run(['gcc','-O2',src,'-o',ex],check=True)
    samples=[list(map(int,x.split())) for x in subprocess.check_output([ex],text=True).splitlines()]
    return {'samples_ticks_ns':samples,'estimated_tsc_hz':statistics.median(t*1e9/n for t,n in samples)}
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    rng=random.Random(87088);rows=[];checks=0
    capability={'rdtscp','constant_tsc','nonstop_tsc'}<=flags()
    domains=['process','raw']+(['tsc'] if capability else [])
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);cc=p/'firin';build(cc);src=p/'case.stc';cp,rp=reference_sources(p)
        cal=calibrate(p) if capability else None
        for name in CASES:
            case=NAMES.index(name);src.write_text(fixture(name));bins={}
            env=dict(os.environ,CASE=str(case));ref=p/'oracle';ref.unlink(missing_ok=True)
            subprocess.run([cc,src,'-o',ref,'--no-opt'],check=True)
            for domain in domains:
                for label in ('default','candidate',*RIVALS):
                    ex=p/(domain+label);ex.unlink(missing_ok=True)
                    if label in ('default','candidate'):
                        cmd=[cc,src,'-o',ex,*(selected(name) if label=='candidate' else [])]
                        if domain!='process':cmd+=['--bench-ssa-tsc' if domain=='tsc' else '--bench-kernel']
                    elif label=='rustc':
                        cmd=[label,'--edition=2021','-C','opt-level=3','-C','target-cpu=native',rp,'-o',ex]
                        if domain=='process':cmd+=['--cfg','ordinary']
                        if domain=='tsc':cmd+=['--cfg','tsc']
                    else:
                        cmd=[label,'-O3','-march=native','-x','c++' if '++' in label else 'c','-std=c++20' if '++' in label else '-std=c17',f'-DCASE={case}',cp,'-o',ex]
                        if domain=='process':cmd+=['-DORDINARY']
                        if domain=='tsc':cmd+=['-DTSC']
                    q=subprocess.run(cmd,capture_output=True,env=env,timeout=120);assert q.returncode==0,(name,domain,label,q.stderr)
                    bins[domain,label]=ex
            for size in (7,127,20000):
                n=min(size,2048) if name.startswith('simd') else size
                v=words_for(name,n,rng);data=struct.pack('<'+'Q'*len(v),*v)
                q=subprocess.run([ref],input=data,capture_output=True,timeout=15)
                assert q.returncode==0 and len(q.stdout)==8 and not q.stderr
                expected=q.stdout;samples={d:{k:[] for k in ('default','candidate',*RIVALS)} for d in domains}
                for j in range(106):
                    order=list(bins);rng.shuffle(order)
                    for domain,label in order:
                        start=time.perf_counter_ns();q=subprocess.run([bins[domain,label]],input=data,capture_output=True,timeout=15)
                        wall=time.perf_counter_ns()-start
                        assert q.returncode==0 and not q.stderr and q.stdout[:8]==expected and len(q.stdout)==(8 if domain=='process' else 16),(name,domain,label,q)
                        value=wall if domain=='process' else struct.unpack_from('<Q',q.stdout,8)[0]
                        if j>=5:samples[domain][label].append(value)
                        checks+=1
                row={'name':name,'size':size,'domains':{d:{k:stats(v) for k,v in x.items()} for d,x in samples.items()}}
                rows.append(row)
                print('V87_CASE '+json.dumps({'name':name,'size':size,'p50':{d:{k:v['p50'] for k,v in x.items()} for d,x in row['domains'].items()}}),flush=True)
        # perf stat is explicitly process-wide, not body-only, and may be blocked by runner policy.
        try:
            q=subprocess.run(['perf','stat','-x,','-e','cycles,instructions,cache-misses,branch-misses','--','/bin/true'],capture_output=True,text=True,timeout=10)
            perf={'available':q.returncode==0,'diagnostic':q.stderr[:2000],'scope':'process capability probe only'}
        except (OSError,subprocess.TimeoutExpired) as e:perf={'available':False,'diagnostic':str(e),'scope':'process capability probe only'}
        report={'head':os.getenv('EXPECTED','local'),'host':host(),'tsc_supported':capability,'tsc_calibration':cal,'perf_probe':perf,'checks':checks,'samples':101,'rows':rows,'metric_units':{'process':'ns','raw':'ns','tsc':'TSC ticks, not core cycles'},'compiler_sha256':digest(cc),'reference_sha256':[digest(cp),digest(rp)]}
        (R/'timer_report.json').write_text(json.dumps(report,indent=2))
        print('V87_REPORT '+json.dumps({k:v for k,v in report.items() if k!='rows'}))
if __name__=='__main__':main()
