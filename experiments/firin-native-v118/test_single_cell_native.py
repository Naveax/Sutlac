"""R04 native differential tests; frozen performance acceptance separate."""
import os,pathlib,random,subprocess,tempfile
from test_affine_array import compile_stc,status,pack,PROFILE,FLAGS,E,MASK

OPT='--virtual-cell-v121'
STATS=OPT+'-stats'

def source(length,op,same):
    rk='w' if same else 'k'
    return (f'array a[{length}]\nlet n=input64\nlet w=input64\nlet k=input64\n'
            f'let v=input64\nlet i=input64\nlet t=input64\nset a[w]=v\nwhile i<n\n'
            f'set t=t{op}a[{rk}]\nset i=i+1\nend\nwrite64 i\nwrite64 t\n'
            'write64 n\nwrite64 w\nwrite64 k\nwrite64 v\nexit 0\n')

def expected(length,op,same,n,w,k,v,i,t):
    if w>=length:return (76,b'',b'')
    if i<n:
        rk=w if same else k
        if rk>=length:return (76,b'',b'')
        cell=v if rk==w else 0
        count=n-i
        if op=='+':t=(t+count*cell)&MASK
        elif op=='-':t=(t-count*cell)&MASK
        elif op=='^':t^=cell if count&1 else 0
        else:t=t*pow(cell,count,1<<64)&MASK
        i=n
    return (0,pack([i,t,n,w,k,v]),b'')

def main():
    rng=random.Random(121121)
    checks=equal=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);cc=p/'firin'
        subprocess.run([os.getenv('CC','gcc'),*FLAGS,E/'firin-native-v116'/'firin_v116.c','-o',cc],check=True)
        for length in (1,16,4096):
            for op in '+-^*':
                for same in (False,True):
                    src=source(length,op,same)
                    old,_=compile_stc(cc,p,src,['--no-opt'],'oracle')
                    new,log=compile_stc(cc,p,src,[*PROFILE,OPT,STATS],'candidate')
                    assert b'V121_CELL sites=1' in log,log
                    keys=sorted({0,length-1,length,MASK})
                    for w in keys:
                        for k in keys:
                            for n,i in ((0,0),(1,0),(7,2),(2,7),(16,0),(0,MASK)):
                                v,t=rng.getrandbits(64),rng.getrandbits(64)
                                args=(n,w,k,v,i,t)
                                assert status(new,pack(list(args)))==status(old,pack(list(args)))==expected(length,op,same,*args),args
                                checks+=1
                    # Huge counts are checked against independent modular formula,
                    # not the intentionally linear no-opt interpreter.
                    for v in (0,1,2,MASK,1<<63):
                        args=(MASK,0,0,v,0,7)
                        assert status(new,pack(list(args)))==expected(length,op,same,*args),args
                        checks+=1
                    for k in range(48):
                        assert status(new,b'x'*k)==status(old,b'x'*k)==(74,b'',b'')
                        checks+=1
                    for disable in ('--no-opt','--no-virtual-array','--no-compose','--no-init-fold','--no-reduce','--no-reg-direct','--no-invariant-cell'):
                        a,_=compile_stc(cc,p,src,[*PROFILE,disable],'a')
                        b,log=compile_stc(cc,p,src,[*PROFILE,disable,OPT,STATS],'b')
                        assert b'V121_CELL sites=0' in log and a.read_bytes()==b.read_bytes(),(disable,log)
                        equal+=1
        src=source(16,'+',False)
        for bad in (src.replace('write64 i','write64 a[w]'),
                    src.replace('set a[w]=v','set a[w]=v\nset a[k]=v+1'),
                    src.replace('set t=t+a[k]','set t=t+a[i]'),
                    src.replace('set i=i+1','set i=i+2')):
            a,_=compile_stc(cc,p,bad,PROFILE,'a')
            b,log=compile_stc(cc,p,bad,[*PROFILE,OPT,STATS],'b')
            assert b'V121_CELL sites=0' in log and a.read_bytes()==b.read_bytes(),log
            equal+=1
    print(f'V121_CELL_NATIVE {checks} PASS {equal} byte_equal',flush=True)

if __name__=='__main__':main()
