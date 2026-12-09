"""R03 native correctness-first; not the independent frozen performance gate."""
import os
import pathlib
import random
import subprocess
import tempfile
from test_affine_array import compile_stc, status, pack, PROFILE, FLAGS, E, MASK
from test_dual_model import physical

OPT = '--dual-square-v120'
STATS = OPT + '-stats'


def source(length, different, adjacent):
    s = f'array a[{length}]\n'
    if different:
        s += f'array b[{length}]\n'
    s += f'let n=input64\nlet x=input64\nlet y=input64\nlet i=0\nlet t=7\nlet u=11\nwhile i<{length}\nset a[i]=((i*i)^x)+y\n'
    if different:
        s += 'set b[i]=((i*i)^y)+x\n'
    s += 'set i=i+1\nend\nset i=0\nwhile i<n\nset t=t+a[i]\n'
    if adjacent:
        s += 'set i=i+1\nend\nset i=0\nwhile i<n\n'
    s += f'set u=u^{"b" if different else "a"}[i]\nset i=i+1\nend\n'
    return s + 'write64 i\nwrite64 t\nwrite64 u\nwrite64 x\nwrite64 y\nwrite64 n\nexit 0\n'


def main():
    rng = random.Random(120121)
    checks = equal = 0
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp)
        cc = p / 'firin'
        subprocess.run([os.getenv('CC', 'gcc'), *FLAGS, E/'firin-native-v116'/'firin_v116.c', '-o', cc], check=True)
        for length in (1, 2, 3, 4, 7, 8, 127, 2048):
            for different, adjacent in ((False,False),(True,False),(False,True),(True,True)):
                src = source(length, different, adjacent)
                old, _ = compile_stc(cc,p,src,['--no-opt'],'oracle')
                new, log = compile_stc(cc,p,src,[*PROFILE,OPT,STATS],'candidate')
                assert b'V120_DUAL sites=1' in log, log
                for n in sorted({0,1,2,3,4,5,length//2,length-1,length,length+1,MASK}):
                    for x,y in [(0,0),(MASK,MASK),(1,MASK),(1<<63,1<<63),*[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(8)]]:
                        data = pack([n,x,y])
                        ref = physical(length,n,x,y,7,11,different,1)
                        want = (76,b'',b'') if ref[0] else (0,pack([n,ref[1],ref[2],x,y,n]),b'')
                        assert status(new,data)==status(old,data)==want,(length,n,x,y,different,adjacent)
                        checks += 1
                for k in range(24):
                    assert status(new,b'x'*k)==status(old,b'x'*k)==(74,b'',b'')
                    checks += 1
                for disable in ('--no-opt','--no-vector','--no-virtual-array','--no-compose','--no-init-fold','--no-reduce','--no-reg-direct'):
                    a,_=compile_stc(cc,p,src,[*PROFILE,disable],'a')
                    b,log=compile_stc(cc,p,src,[*PROFILE,disable,OPT,STATS],'b')
                    assert b'V120_DUAL sites=0' in log and a.read_bytes()==b.read_bytes(),(disable,log)
                    equal += 1
        src=source(127,False,True)
        for bad in (src.replace('let i=0','let i=1'),src.replace('i<127','i<126'),
                    src.replace('set i=0\nwhile i<n','set i=1\nwhile i<n',1),
                    src.replace('set t=t+a[i]','set t=t^a[i]'),
                    src.replace('write64 i','write64 a[0]'),
                    src.replace('set u=u^a[i]','set u=u^a[0]'),
                    src.replace('i*i','i*x')):
            a,_=compile_stc(cc,p,bad,PROFILE,'a')
            b,log=compile_stc(cc,p,bad,[*PROFILE,OPT,STATS],'b')
            assert b'V120_DUAL sites=0' in log and a.read_bytes()==b.read_bytes(),log
            equal += 1
    print(f'V120_DUAL_NATIVE {checks} PASS {equal} byte_equal',flush=True)


if __name__ == '__main__':
    main()
