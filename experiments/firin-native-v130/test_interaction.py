"""Non-scored interaction gate. Test each pair without training."""
import itertools,json,os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
V=R.parent/'firin-native-v110'
sys.path.insert(0,str(V))
from fixtures import NAMES,fixture,sizes,words_for
from support import pack,run
from profile import PROFILE,FROZEN_V117,EXPERIMENTS,FLOOR,GFNI,ALL
from verify_pins import verify
sys.path.insert(0,str(R.parent/'firin-native-v108'))
from test_v108 import powers,oracle,source
CASES=('simd_add_127','simd_xor_512','dual_same','cell_mul','mod_const_7',
       'coupled_compact','super45','ssa_dag_32','largegold','empty')
def flags_for(selected):
    out=list(PROFILE)
    for x in selected:
        if x==FLOOR:out=[FLOOR if k==FROZEN_V117[1] else k for k in out]
        elif x==GFNI:out=[GFNI if k==FROZEN_V117[2] else k for k in out]
        else:out.append(x)
    return out
def main():
    verify()
    opts=[*EXPERIMENTS,FLOOR,GFNI]
    configs=[[],*[[x] for x in opts],*map(list,itertools.combinations(opts,2)),opts]
    checks=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);cc=p/'cc'
        subprocess.run([os.getenv('CC','gcc'),'-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2',R.parent/'firin-native-v116'/'firin_v116.c','-o',cc],check=True)
        for name in CASES:
            rng=random.Random(35035+NAMES.index(name))
            tr,ho,fin=sizes(name)
            for n in (*tr,*ho):words_for(name,n,rng)
            data=[pack(words_for(name,n,rng)) for n in fin[:3]]
            src=p/'case.stc';src.write_text(fixture(name));ref=p/'ref'
            subprocess.run([cc,src,'-o',ref,'--no-opt'],check=True)
            want=[run(ref,x,False) for x in data]
            for selected in configs:
                flags=flags_for(selected)
                ex=p/'candidate';ex.unlink(missing_ok=True)
                subprocess.run([cc,src,'-o',ex,*flags],check=True)
                for x,y in zip(data,want):assert run(ex,x,False)==y,(name,flags,x.hex());checks+=1
        assert checks==len(CASES)*len(configs)*3
        classical=checks
        # The GF2 no-opt loop is not a feasible reference for 64-bit
        # counts. Reconstruct exact matrix powers and verify all original
        # frozen checksums before testing each option combination.
        frozen=json.loads((R.parent/'firin-native-v116'/'frozen_v110_gf2_inputs.json').read_text())['rows']
        assert len(frozen)==15 and len({row['n'] for row in frozen})==15
        pows=powers();data=[];want=[]
        for row in frozen:
            raw=bytes.fromhex(row['input']);n,i,x=struct.unpack('<3Q',raw)
            assert str(n)==row['n'] and i==0
            expected=pack([oracle(pows,n,x)])
            assert expected.hex()==row['checksum']
            data.append(raw);want.append(expected)
        src=p/'gf2.stc';src.write_text(source(False))
        for selected in configs:
            flags=flags_for(selected);ex=p/'gf2-candidate';ex.unlink(missing_ok=True)
            subprocess.run([cc,src,'-o',ex,*flags],check=True)
            for x,y in zip(data,want):
                assert run(ex,x,False)==y,('gf2',flags,x.hex());checks+=1
        assert checks==classical+15*len(configs)
    print('V130_INTERACTION',checks,'PASS',len(configs),'configurations',
          'classical',classical,'gf2',checks-classical,flush=True)
if __name__=='__main__':main()
