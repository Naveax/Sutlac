"""Replay frozen V110 SSA inputs and measure timed-binary identity controls."""
import importlib.util,json,os,pathlib,random,subprocess,sys,tempfile
from test_v116 import build
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v110'))
# test_v116 imports V100 fixtures transitively; load exact V110 by path.
spec=importlib.util.spec_from_file_location('fixtures_v110_exact',R.parent/'firin-native-v110'/'fixtures.py')
frozen=importlib.util.module_from_spec(spec);spec.loader.exec_module(frozen)
NAMES,fixture,words_for,sizes=frozen.NAMES,frozen.fixture,frozen.words_for,frozen.sizes
from support import pack,run,host,digest
from final_bench import stats
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    name='ssa_mem_128';case=NAMES.index(name);rng=random.Random(35035+case)
    tr,ho,fin=sizes(name)
    for n in (*tr,*ho):words_for(name,n,rng)
    inputs=[words_for(name,n,rng) for n in fin]
    rows=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);src=p/'case.stc';src.write_text(fixture(name))
        ccs={v:p/f'cc{v}' for v in (80,89,99,109)}
        for v,cc in ccs.items():build(cc,v)
        modes={'v80':(80,'--auto-math'),'v89':(89,'--auto-v89'),'v99':(99,'--auto-v99'),'v109':(109,'--auto-v109')}
        timed={};ordinary={};meta={}
        for label,(v,flag) in modes.items():
            timed[label]=p/(label+'-timed');ordinary[label]=p/(label+'-ordinary')
            for path,flags in ((timed[label],[flag,'--bench-kernel']),(ordinary[label],[flag])):
                subprocess.run([ccs[v],src,'-o',path,*flags],check=True,timeout=60)
            meta[label]={'timed_sha256':digest(timed[label]),'ordinary_sha256':digest(ordinary[label]),'timed_bytes':timed[label].stat().st_size}
        ref=p/'ref';subprocess.run([ccs[109],src,'-o',ref,'--no-opt'],check=True)
        # Two separate pathnames, exact same executable bytes: measure noise floor.
        clone=p/'v109-clone';clone.write_bytes(timed['v109'].read_bytes());clone.chmod(0o755)
        timed['v109-clone']=clone
        assert digest(clone)==meta['v109']['timed_sha256']
        for words in inputs[-3:]:
            data=pack(words);want=run(ref,data,False)
            for binary in ordinary.values():assert run(binary,data,False)==want
            vals={k:[] for k in timed}
            for repeat in range(106):
                order=list(timed);rng.shuffle(order)
                for k in order:
                    ns=run(timed[k],data,True,want)
                    if repeat>=5:vals[k].append(ns)
            row={'n':words[0],'input_hex':data.hex(),'checksum':want.hex(),'stats':{k:stats(v) for k,v in vals.items()}}
            rows.append(row)
            print('SSA_V110_REPLAY',json.dumps({'n':words[0],'p50':{k:v['median'] for k,v in row['stats'].items()},'timed_hashes':{k:v['timed_sha256'] for k,v in meta.items()}}),flush=True)
    (R/'ssa_v110_replay.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'host':host(),'fixture':name,'meta':meta,'rows':rows},indent=2))
if __name__=='__main__':main()
