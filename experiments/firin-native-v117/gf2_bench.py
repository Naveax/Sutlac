"""Separate full-width GF2 acceptance; independent matrix oracle and strong
forward/inverse matrix lookup rivals. Compile generation cost recorded, no training."""
import json,os,pathlib,random,statistics,subprocess,sys,tempfile,time
OUT=pathlib.Path(__file__).resolve().parent
R=OUT.parent/'firin-native-v110'
sys.path.insert(0,str(R))
from support import pack,run,digest,host
from goal import compare,RIVALS
from final_bench import stats,compile_one,FLAGS
from v117_native import measure
from profile import PROFILE
sys.path.insert(0,str(R.parent/'firin-native-v108'))
from test_v108 import powers,oracle,source,MASK,step,apply,compose
NS=(0,1,8,256,257,1024,32749,1<<20,1<<40,1<<63,(1<<63)|7,MASK^(1<<63),MASK-33,MASK-1,MASK)
def inverse(x):
    for k in (17,34):x^=x<<k&MASK
    for k in (7,14,28,56):x^=x>>k
    for k in (13,26,52):x^=x<<k&MASK
    return x
def matrices():
    f=powers();b=[[inverse(1<<i) for i in range(64)]]
    for _ in range(63):b.append(compose(b[-1],b[-1]))
    for i in range(64):
        for j in range(64):assert apply(f[i],b[i][j])==1<<j
    return f,b
def references(p,f,b):
    c='#ifndef _GNU_SOURCE\n#define _GNU_SOURCE\n#endif\n/* generated exact GF2 matrix powers, no profile */\n#include <stdint.h>\n'
    rs='// generated exact GF2 matrix powers, no profile\n'
    for name,table in [('FWD',f),('INV',b)]:
        c+=f'static const uint64_t {name}[64][64]={{\n'+',\n'.join('{'+','.join(f'UINT64_C(0x{x:016x})' for x in row)+'}' for row in table)+'};\n'
        rs+=f'static {name}:[[u64;64];64]=[\n'+',\n'.join('['+','.join(f'0x{x:016x}' for x in row)+']' for row in table)+'];\n'
    c+= (R/'gf2_ref.c').read_text();rs+=(R/'gf2_ref.rs').read_text()
    cp=p/'gf2.c';rp=p/'gf2.rs';cp.write_text(c);rp.write_text(rs);return cp,rp
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(110110)
    f,b=matrices();rows=[];checks=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);start=time.perf_counter_ns();cp,rp=references(p,f,b);generation=time.perf_counter_ns()-start
        src=p/'case.stc';src.write_text(source(False))
        cc=p/'firin';v109=p/'v109';old=p/'oldcc';launcher=p/'launch'
        for ex,inp in [(cc,R.parent/'firin-native-v116'/'firin_v116.c'),(v109,R.parent/'firin-native-v109'/'firin_v109.c'),(old,R.parent/'firin-native-v108'/'firin_v108.c'),(launcher,R/'launch.c')]:
            subprocess.run([os.getenv('CC','gcc'),*FLAGS,inp,'-o',ex],check=True)
        env=dict(os.environ);timed={};ordinary={};commands={};meta={}
        for label in ('Firin auto','Firin V109','Firin V108',*RIVALS):
            ex=p/(label.replace(' ','_')+'raw');out=p/(label.replace(' ','_')+'wall')
            if label.startswith('Firin'):
                base=[cc if label=='Firin auto' else v109 if label=='Firin V109' else old,src,'-o']
                flags=PROFILE if label=='Firin auto' else ['--auto-v109'] if label=='Firin V109' else ['--gf2-v108']
                tc=[*base,ex,*flags,'--bench-kernel'];oc=[*base,out,*flags]
            elif label=='rustc':
                base=[label,'--edition=2021','-C','opt-level=3','-C','target-cpu=native',rp]
                tc=[*base,'-o',ex];oc=[*base,'--cfg','ordinary','-o',out]
            else:
                base=[label,'-O3','-march=native','-x','c++' if '++' in label else 'c','-std=c++20' if '++' in label else '-std=c17',cp]
                tc=[*base,'-o',ex];oc=[*base,'-DORDINARY','-o',out]
            compile_one(tc,ex,env);timed[label]=ex;ordinary[label]=out;commands[label]=oc
        ct={k:[] for k in commands}
        for _ in range(5):
            order=list(commands);rng.shuffle(order)
            for k in order:ct[k].append(compile_one(commands[k],ordinary[k],env))
        for k in commands:meta[k]={'compile_ns':stats(ct[k]),'bytes':ordinary[k].stat().st_size,'sha256':digest(ordinary[k]),'command':list(map(str,commands[k]))}
        frozen=json.loads((R.parent/'firin-native-v116'/'frozen_v110_gf2_inputs.json').read_text())
        assert len(frozen['rows'])==15
        import struct
        for record in frozen['rows']:
            data=bytes.fromhex(record['input']);n,i,x=struct.unpack('<3Q',data)
            assert i==0 and str(n)==record['n']
            expected=pack([oracle(f,n,x)]);assert expected.hex()==record['checksum']
            for k in timed:
                run(timed[k],data,True,expected);assert run(ordinary[k],data,False)==expected;checks+=2
            body={k:[] for k in timed};wall={k:[] for k in timed}
            for i in range(106):
                order=list(timed);rng.shuffle(order)
                for k in order:
                    v=run(timed[k],data,True,expected)
                    if i>=5:body[k].append(v)
            for i in range(36):
                order=list(timed);rng.shuffle(order)
                for k in order:
                    start=time.perf_counter_ns();got=run(ordinary[k],data,False);v=time.perf_counter_ns()-start
                    assert got==expected
                    if i>=5:wall[k].append(v)
            native=measure(launcher,ordinary,data,p)
            result={k:{**meta[k],'body_ns':stats(body[k]),'process_ns':stats(wall[k]),'native_process_ns':stats(native[k])} for k in timed}
            row={'n':str(n),'input':data.hex(),'checksum':expected.hex(),'results':result,'goal':compare(result,True)}
            rows.append(row);print('V117_GF2_CASE '+json.dumps({'n':str(n),'goal':row['goal']}),flush=True)
        report={'head':os.getenv('EXPECTED','local'),'bootstrap':os.getenv('CC','gcc'),'host':host(),'checks':checks,'generation_ns':generation,'training_ns':0,'source_hashes':{'c':digest(cp),'rust':digest(rp),'stc':digest(src),'compiler':digest(R.parent/'firin-native-v116'/'firin_v116.c'),'v109':digest(R.parent/'firin-native-v109'/'firin_v109.c'),'profile':digest(OUT/'profile.py')},'rows':rows}
    assert checks==240,checks
    report['flags']=PROFILE
    report['performance_gate']='PASS' if all(all(v['pass'] for v in row['goal'].values()) for row in rows) else 'NO-GO'
    (OUT/'gf2_report.json').write_text(json.dumps(report,indent=2))
    print('V117_GF2_REPORT',checks,'PASS',flush=True)
if __name__=='__main__':main()
