"""Exact floor fallback layout ablation. Diagnostic only, no tuning or promotion."""
import json,os,pathlib,random,re,shutil,statistics,struct,subprocess,sys,tempfile
from test_v116 import FLAGS,expected,pack
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v110'))
from fixtures import fixture
from support import run,host,digest
from final_bench import stats
def replace_one(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new,1)
def variant(source,alignment):
    a=source.index('static void pair_floor_consume(')
    b=source.index('static size_t pair_progression_loop(',a)
    body=source[a:b]
    if alignment is not None:
        # ELF text base is page-aligned; HDR+n is the virtual address offset.
        body=replace_one(body,'    size_t euclid=n;',f'    while(((HDR+n)&63u)!={alignment}u)emit(0x90);\n    size_t euclid=n;')
    body=replace_one(body,'    jump(0,end);patch_near(small,n);',
        '    fprintf(stderr,"FLOOR_LAYOUT bit=%zu euclid=%zu tail=%zu\\n",(size_t)HDR+bit,(size_t)HDR+euclid,(size_t)HDR+n);\n    jump(0,end);patch_near(small,n);')
    return source[:a]+body+source[b:]
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    rng=random.Random(116140);source_path=R/'firin_v116.c';source=source_path.read_text()
    records=[r for r in json.loads((R/'frozen_v110_regressions.json').read_text())['rows'] if r['case']!='ssa_mem_128']
    assert len(records)==3
    rows=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);compilers={};compiler_meta={}
        for alignment in (None,0,16,32,48):
            tag='original' if alignment is None else f'align{alignment}'
            src=p/(tag+'.c');src.write_text(variant(source,alignment))
            exe=p/(tag+'-cc')
            q=subprocess.run([os.getenv('CC','cc'),*FLAGS,'-I',str(R),src,'-o',exe],capture_output=True,timeout=120)
            assert q.returncode==0,(tag,q.stderr.decode(errors='replace'))
            compilers[tag]=exe;compiler_meta[tag]={'source_sha256':digest(src),'compiler_sha256':digest(exe),'euclid_alignment':alignment}
        baseline=p/'baseline-cc'
        q=subprocess.run([os.getenv('CC','cc'),*FLAGS,source_path,'-o',baseline],capture_output=True,timeout=120)
        assert q.returncode==0,q.stderr.decode(errors='replace')
        for record in records:
            data=bytes.fromhex(record['input']);v=struct.unpack('<5Q',data);assert v[0]==int(record['n'])
            want=pack((expected(v[0],0,*v[1:],0,0)[-1],))
            src=p/'case.stc';src.write_text(fixture(record['case']))
            bins={};meta={}
            for tag,cc in compilers.items():
                for mode,flags in (('legacy',['--auto-v109']),('cost12',['--auto-v109','--floor-v116-period-cost12'])):
                    label=mode+'-'+tag;ex=p/label;ordinary=p/(label+'-ordinary')
                    for out,timed in ((ex,True),(ordinary,False)):
                        out.unlink(missing_ok=True)
                        q=subprocess.run([cc,src,'-o',out,*flags,*(['--bench-kernel'] if timed else [])],capture_output=True,timeout=60)
                        assert q.returncode==0,q.stderr
                        if timed:
                            locations=[tuple(map(int,x)) for x in re.findall(rb'FLOOR_LAYOUT bit=(\d+) euclid=(\d+) tail=(\d+)',q.stderr)]
                            assert len(locations)==1,(label,q.stderr)
                            bit,euclid,tail=locations[0]
                            align=compiler_meta[tag]['euclid_alignment']
                            assert align is None or euclid%64==align,(label,locations)
                            meta[label]={'bit_offset':bit,'euclid_offset':euclid,'tail_offset':tail,'euclid_mod64':euclid%64,'timed_sha256':digest(ex)}
                    if tag=='original':
                        for out,timed in ((ex,True),(ordinary,False)):
                            control=p/'control';control.unlink(missing_ok=True)
                            q=subprocess.run([baseline,src,'-o',control,*flags,*(['--bench-kernel'] if timed else [])],capture_output=True,timeout=60)
                            assert q.returncode==0,q.stderr
                            assert out.read_bytes()==control.read_bytes(),(label,'diagnostic logging altered emitted bytes',timed)
                    assert run(ordinary,data,False)==want,(label,record)
                    run(ex,data,True,want);bins[label]=ex
                    meta[label]['ordinary_sha256']=digest(ordinary)
                    # Capture exact hot-loop bytes, not just a compiler hash.
                    meta[label]['euclid_hex']=ex.read_bytes()[euclid:tail].hex()
            for mode in ('legacy','cost12'):
                k=mode+'-original';clone=p/(mode+'-aa');shutil.copy2(bins[k],clone)
                assert clone.read_bytes()==bins[k].read_bytes()
                bins[mode+'-aa']=clone;meta[mode+'-aa']=dict(meta[k])
            labels=list(bins);raw={k:[] for k in labels};blocks=[]
            for _ in range(5):
                vals={k:[] for k in labels};orders=[]
                for _ in range(2):
                    order=labels[:];rng.shuffle(order)
                    rotations=list(range(len(labels)));rng.shuffle(rotations)
                    for off in rotations:
                        seq=order[off:]+order[:off];orders.append(seq)
                        for k in seq:vals[k].append(run(bins[k],data,True,want))
                for k in labels:raw[k].extend(vals[k])
                blocks.append({'orders':orders,'raw':vals,'p50':{k:statistics.median(v) for k,v in vals.items()}})
            med={k:statistics.median(v) for k,v in raw.items()}
            row={**record,'checksum':want.hex(),'meta':meta,'blocks':blocks,'stats':{k:stats(v) for k,v in raw.items()}}
            rows.append(row)
            print('FLOOR_LAYOUT_BENCH',json.dumps({'case':record['case'],'n':record['n'],'p50':med,'offsets':{k:v['euclid_mod64'] for k,v in meta.items()},'blocks':[b['p50'] for b in blocks]}),flush=True)
    (R/'floor_layout_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'bootstrap':os.getenv('CC','cc'),'host':host(),'base_source_sha256':digest(source_path),'compiler_variants':compiler_meta,'samples_per_mode':120,'training_ns':0,'rows':rows,'acceptance':'diagnostic only; no automatic alignment selection'},indent=2))
if __name__=='__main__':main()
