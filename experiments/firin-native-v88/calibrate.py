"""Pinned raw-clock microkernels. No inferred core cycles."""
import ctypes as C,json,os,pathlib,random,statistics,subprocess,tempfile,time
R=pathlib.Path(__file__).resolve().parent
UNROLL=64
LOOPS=2000
SAMPLES=31
REGS=['%r8','%r9','%r10','%r11']
def asm(op,lane):
    r=REGS[lane]
    return {'add':f'add $3,{r}','sub':f'sub $3,{r}','xor':f'xor $3,{r}',
         'and':f'and $127,{r}','or':f'or $3,{r}','imul':f'imul $3,{r},{r}',
         'lea':f'lea 3({r},{r},2),{r}','shl':f'shl $1,{r}','shr':f'shr $1,{r}',
         'cmov':f'cmp $0,{r}\n cmovne %rsi,{r}',
         'branch':f'cmp $0,{r}\n je 2f\n2:',
         'mov':f'mov {r},%rax\n mov %rax,{r}',
         'stack':f'mov {r},{lane*8}(%rsp)\n mov {lane*8}(%rsp),{r}',
         'div':'xor %edx,%edx\n div %rsi',
         'sse2':f'paddq %xmm4,%xmm{lane}',
         'avx2':f'vpaddq %ymm4,%ymm{lane},%ymm{lane}',
         'avx512':f'vpaddq %zmm4,%zmm{lane},%zmm{lane}',
         'transfer':f'movq {r},%xmm{lane}\n movq %xmm{lane},{r}',
         'empty':''}[op]
def kernel(op,lanes):
    name=f'k_{op}_{lanes}'
    init=[]
    for i in range(5):
        if op=='sse2':init.append(f'pxor %xmm{i},%xmm{i}')
        elif op=='avx2':init.append(f'vpxor %ymm{i},%ymm{i},%ymm{i}')
        elif op=='avx512':init.append(f'vpxord %zmm{i},%zmm{i},%zmm{i}')
    return '\n'.join([f'.globl {name}',f'.type {name},@function',f'{name}:',
        'sub $32,%rsp','mov %rdi,%rcx','mov $3,%rsi','mov $17,%rax',
        ['mov $19,%r8','mov $20,%r9','mov $21,%r10','mov $22,%r11'][0],
        'mov $20,%r9','mov $21,%r10','mov $22,%r11',*init,'1:',
        *[asm(op,j%lanes) for j in range(UNROLL)],'dec %rcx','jnz 1b',
        *(['vzeroupper'] if op in ('avx2','avx512') else []),'add $32,%rsp','ret',
        f'.size {name},.-{name}'])
def main():
    old=os.sched_getaffinity(0);os.sched_setaffinity(0,{min(old)})
    try:
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t);c=p/'key.c';a=p/'kernels.S';lib=p/'bench.so'
            c.write_text('#include "cpu_key.h"\nvoid key(uint64_t *k){v88_cpu_key(k);}\n')
            ops='empty add sub xor and or imul lea shl shr cmov branch mov stack div transfer sse2 avx2 avx512'.split()
            specs=[(op,l) for op in ops for l in ((1,) if op in ('empty','div') else (1,4))]
            a.write_text('.text\n'+'\n'.join(kernel(*x) for x in specs)+'\n.section .note.GNU-stack,"",@progbits\n')
            cc=os.getenv('CC','cc')
            now=lambda:time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
            start=now()
            subprocess.run([cc,'-O2','-shared','-fPIC','-I',str(R),str(c),str(a),'-o',str(lib)],check=True)
            compile_ns=now()-start
            obj=C.CDLL(str(lib));key=(C.c_uint64*7)();obj.key.argtypes=[C.POINTER(C.c_uint64)];obj.key.restype=None;obj.key(key)
            k=list(key);avx=(k[4]&(1<<28)) and (k[4]&(1<<27)) and (k[6]&6)==6
            avx2=bool(avx and k[5]&(1<<5));avx512=bool(avx and k[5]&(1<<16) and (k[6]&0xe6)==0xe6)
            specs=[(op,l) for op,l in specs if (op!='avx2' or avx2) and (op!='avx512' or avx512)]
            funcs={f'{op}/{l}':getattr(obj,f'k_{op}_{l}') for op,l in specs}
            for f in funcs.values():f.argtypes=[C.c_uint64];f.restype=None;f(LOOPS)
            rows={name:[] for name in funcs};rng=random.Random(88088)
            for _ in range(SAMPLES):
                order=list(funcs);rng.shuffle(order)
                for name in order:
                    start=now();funcs[name](LOOPS);rows[name].append(now()-start)
            report={name:{'raw_ns':v,'p50_ns':statistics.median(v),'p95_ns':sorted(v)[(len(v)*95+99)//100-1],
                'mad_ns':statistics.median(abs(x-statistics.median(v)) for x in v),
                'ns_per_group':statistics.median(v)/(LOOPS*UNROLL)} for name,v in rows.items()}
            baseline=report['add/1']['p50_ns']
            weights=[max(1,min(64,round(4*report[x+'/1']['p50_ns']/baseline))) for x in ('add','sub','xor','imul','div','stack','stack')]
            (R/'cost_profile.txt').write_text('FIRIN_COST_V88\n'+' '.join(map(str,k))+'\n'+' '.join(map(str,weights))+'\n')
            try:
                perf=subprocess.run(['perf','stat','-e','cycles,instructions','--','/bin/true'],capture_output=True,text=True,timeout=10)
                pmu={'available':perf.returncode==0,'diagnostic':perf.stderr[:2000]}
            except (OSError,subprocess.TimeoutExpired) as e:pmu={'available':False,'diagnostic':str(e)}
            cpu=pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0]
            meta={'head':os.getenv('EXPECTED','local'),'cpuinfo':cpu,'cpu_key':k,'affinity':list(os.sched_getaffinity(0)),
                  'avx2':avx2,'avx512':avx512,'compiler':subprocess.check_output([cc,'--version'],text=True).splitlines()[0],
                  'compile_ns':compile_ns,'loops':LOOPS,'unroll':UNROLL,'samples':SAMPLES,'weights':weights,'pmu_probe':pmu,
                  'units':'raw monotonic ns per instruction group; includes loop/call overhead; no core cycles','rows':report}
            (R/'calibration.json').write_text(json.dumps(meta,indent=2))
            print('V88_CALIBRATION',json.dumps({**meta,'rows':{name:{k:v for k,v in row.items() if k!='raw_ns'} for name,row in report.items()}}),flush=True)
    finally:os.sched_setaffinity(0,old)
if __name__=='__main__':main()
