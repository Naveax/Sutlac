"""Native launch ablation: preserve code bytes, RX mapping and NX stack.
Diagnostic only. No automatic layout selection or process-boundary subtraction."""
import json,os,pathlib,random,shutil,struct,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[2];E=ROOT/'experiments';V=E/'firin-native-v110';OUT=pathlib.Path(__file__).resolve().parent
sys.path[:0]=[str(V),str(E/'firin-native-v117')]
from fixtures import NAMES,fixture,words_for,sizes
from support import pack,run,digest,host
from final_bench import FLAGS,stats,compile_one
from profile import PROFILE
HDR=176
CASES=('constant','register','scheduled','large22','ssa_mem_128','ipa_projection','dual_adjacent','fib_compact')
LAYOUTS={'base1m':(0x100000,4096),'base2m':(0x200000,4096),'base16m':(0x1000000,4096),'base4g':(0x100000000,4096),'align64k':(0x400000,65536),'align2m':(0x400000,2097152)}
def patch(raw,base,align):
    assert raw[:7]==b'\x7fELF\x02\x01\x01'
    assert struct.unpack_from('<HHI',raw,16)==(2,62,1)
    assert struct.unpack_from('<Q',raw,24)[0]==0x400000+HDR
    assert struct.unpack_from('<Q',raw,32)[0]==64
    assert struct.unpack_from('<HHH',raw,52)==(64,56,2)
    assert struct.unpack_from('<II6Q',raw,64)==(1,5,0,0x400000,0x400000,len(raw),len(raw),4096)
    assert struct.unpack_from('<II6Q',raw,120)==(0x6474e551,6,0,0,0,0,0,16)
    assert base>=65536 and base%align==0 and align>=4096
    out=bytearray(raw)
    for off,v in ((24,base+HDR),(80,base),(88,base),(112,align)):struct.pack_into('<Q',out,off,v)
    assert out[HDR:]==raw[HDR:] and out[120:HDR]==raw[120:HDR]
    return bytes(out)
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(117500);rows=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';launcher=p/'launch'
        for out,src in ((cc,E/'firin-native-v116'/'firin_v116.c'),(launcher,V/'launch.c')):
            q=subprocess.run([os.getenv('CC','gcc'),*FLAGS,src,'-o',out],capture_output=True,timeout=120)
            assert q.returncode==0,q.stderr
        env=dict(os.environ)
        for name in CASES:
            case=NAMES.index(name);local=random.Random(35035+case);tr,ho,fin=sizes(name)
            for n in (*tr,*ho):words_for(name,n,local)
            final=[words_for(name,n,local) for n in fin];data=pack(final[-2])
            src=p/'case.stc';src.write_text(fixture(name))
            ref=p/'ref';original=p/'original';rival=p/'gcc'
            compile_one([cc,src,'-o',ref,'--no-opt'],ref,env)
            want=run(ref,data,False)
            compile_one([cc,src,'-o',original,*PROFILE],original,env)
            compile_one(['gcc','-O3','-march=native','-std=c17',f'-DCASE={case}','-DORDINARY',V/'reference.c','-o',rival],rival,env)
            raw=original.read_bytes();bins={'original':original,'gcc':rival}
            for label,(base,align) in LAYOUTS.items():
                ex=p/label;ex.write_bytes(patch(raw,base,align));ex.chmod(0o700);bins[label]=ex
            aa=p/'aa';shutil.copy2(original,aa);bins['aa']=aa
            assert aa.read_bytes()==raw
            for ex in bins.values():assert run(ex,data,False)==want
            inp=p/'input.bin';inp.write_bytes(data)
            samples={k:[] for k in bins};blocks=[]
            # Retain the original launcher and its original 101 samples,
            # shuffle argument order independently for every complete block.
            for _ in range(3):
                labels=list(bins);rng.shuffle(labels);vals={k:[] for k in labels}
                q=subprocess.run([launcher,inp,*[bins[k] for k in labels]],capture_output=True,text=True,timeout=180)
                assert q.returncode==0,q.stderr
                for line in q.stdout.splitlines():
                    i,ns=map(int,line.split());assert 0<=i<len(labels) and ns>0
                    vals[labels[i]].append(ns)
                assert all(len(v)==101 for v in vals.values())
                for k,v in vals.items():samples[k].extend(v)
                blocks.append({'order':labels,'stats':{k:stats(v) for k,v in vals.items()}})
            row={'case':name,'input':data.hex(),'checksum':want.hex(),'code_sha256':__import__('hashlib').sha256(raw[HDR:]).hexdigest(),'elf_sha256':{k:digest(v) for k,v in bins.items()},'blocks':blocks,'stats':{k:stats(v) for k,v in samples.items()}}
            rows.append(row)
            print('STARTUP_LAYOUT',json.dumps({'case':name,'p50':{k:v['median'] for k,v in row['stats'].items()},'aa_blocks':[b['stats']['aa']['median']/b['stats']['original']['median'] for b in blocks]}),flush=True)
    (OUT/'startup_layout_report.json').write_text(json.dumps({'head':os.getenv('EXPECTED','local'),'host':host(),'bootstrap':os.getenv('CC','gcc'),'profile':PROFILE,'layouts':LAYOUTS,'samples_per_variant':303,'training_ns':0,'rows':rows},indent=2))
if __name__=='__main__':main()
