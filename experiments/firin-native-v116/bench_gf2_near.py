"""Same-host GF2 near-power candidate vs all preserved explicit modes."""
import json,os,pathlib,random,struct,subprocess,sys,tempfile,time
from test_v116 import build,pack,MASK
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v115'))
from test_v115 import source,powers,expected
sys.path.insert(0,str(R.parent/'firin-native-v110'))
from final_bench import stats,compile_one
from support import run,host,digest
from gf2_bench import matrices,references
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    rng=random.Random(116601);pows=powers();rows=[]
    counts=[0,1,127,255,256,257,287,288,479,480,511,512,513,1024,32735,32736,32749,32768,32799,32800,1048576,1<<40,1<<63,MASK-1,MASK,0x5555555555555555,0xf0f0f0f0f0f0f0f0]
    inputs=[(n,0,rng.getrandbits(64)) for n in counts]
    frozen=json.loads((R/'frozen_v110_gf2_inputs.json').read_text())
    assert len(frozen['rows'])==15
    historical=[]
    for row in frozen['rows']:
        v=struct.unpack('<3Q',bytes.fromhex(row['input']))
        assert v[0]==int(row['n']) and v[1]==0
        assert pack((expected(pows,1,*v)[0],)).hex()==row['checksum']
        historical.append(v)
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'cc';build(cc);src=p/'case.stc'
        start=time.perf_counter_ns();forward,inverse=matrices();cp,rp=references(p,forward,inverse);generation_ns=time.perf_counter_ns()-start
        reference_hashes={'c':digest(cp),'rust':digest(rp)}
        modes={'v109':['--auto-v109'],'v111':['--gf2-window-v111=4'],'v112':['--gf2-pclmul-v112'],'v113':['--gf2-adaptive-v113'],'v114':['--gf2-general-v114'],'v115':['--gf2-cache-v115'],'near':['--gf2-near-v116'],'shared':['--gf2-near-shared-v116'],'cmov':['--gf2-near-cmov-v116'],'window':['--gf2-near-window-v116'],'compact4':['--gf2-near-compact4-v116'],'compact4-window':['--gf2-near-compact4-window-v116'],'compact8':['--gf2-near-compact8-v116'],'fused':['--gf2-fuse-v116'],'unroll4':['--gf2-near-unroll4-v116'],'unroll8':['--gf2-near-unroll8-v116'],'fused-wide':['--gf2-fuse-wide-v116'],'field4':['--gf2-field4-v116'],'field8':['--gf2-field8-v116'],'field8-mask':['--gf2-field8-mask-v116'],'fused-group':['--gf2-fuse-group-v116'],'fused-sparse':['--gf2-fuse-sparse-v116'],'matrix-near':['--gf2-matrix-near-v117'],'matrix2-near':['--gf2-matrix2-near-v117'],'matrix-hybrid':['--gf2-matrix-hybrid-v117']}
        for copies in (1,2,4,8):
            src.write_text(source(copies,multi=False));bins={};meta={}
            for name,flags in modes.items():
                ex=p/name
                ct=[compile_one([cc,src,'-o',ex,*flags,'--bench-kernel'],ex,dict(os.environ)) for _ in range(5)]
                bins[name]=ex;meta[name]={'bytes':ex.stat().st_size,'sha256':digest(ex),'compile_ns':stats(ct)}
            if copies==1:
                for name in ('gcc','clang','g++','clang++','rustc'):
                    ex=p/name
                    if name=='rustc':cmd=[name,'--edition=2021','-C','opt-level=3','-C','target-cpu=native',rp,'-o',ex]
                    else:cmd=[name,'-O3','-march=native','-x','c++' if '++' in name else 'c','-std=c++20' if '++' in name else '-std=c17',cp,'-o',ex]
                    ct=[compile_one(cmd,ex,dict(os.environ)) for _ in range(5)]
                    bins[name]=ex;meta[name]={'bytes':ex.stat().st_size,'sha256':digest(ex),'compile_ns':stats(ct)}
            cases=[('near-original',v) for v in inputs]
            if copies==1:cases.extend(('v110-frozen',v) for v in historical)
            for dataset,v in cases:
                data=pack(v);want=pack((expected(pows,copies,*v)[0],));vals={k:[] for k in bins}
                for j in range(106):
                    order=list(bins);rng.shuffle(order)
                    for k in order:
                        ns=run(bins[k],data,True,want)
                        if j>=5:vals[k].append(ns)
                row={'dataset':dataset,'copies':copies,'n':str(v[0]),'input':data.hex(),'meta':meta,'stats':{k:stats(x) for k,x in vals.items()}}
                rows.append(row)
                print('GF2_NEAR_BENCH',json.dumps({'dataset':dataset,'copies':copies,'n':str(v[0]),'p50':{k:x['median'] for k,x in row['stats'].items()}}),flush=True)
    (R/'gf2_near_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'host':host(),'reference_generation_ns':generation_ns,'reference_source_sha256':reference_hashes,'rows':rows},indent=2))
if __name__=='__main__':main()
