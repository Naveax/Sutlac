"""R08 emitted full-live-state matrix recurrence differential gate."""
import os,pathlib,random,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v116'))
from test_v116 import build,pack,MASK
BASE=['--auto-v109','--floor-v116-period-adapt12','--gf2-fuse-sparse-v116']
OPT='--cayley-v125'
STATS=OPT+'-stats'
def source(fib):
    body='set c=a\nset a=a+b\nset b=c\n' if fib else 'set a=a*3+b+7\nset b=b*5+a\n'
    return 'let n=input64\nlet a=input64\nlet b=input64\nlet c=input64\nlet i=input64\nwhile i<n\n'+body+'set i=i+1\nend\nwrite64 a\nwrite64 b\nwrite64 c\nwrite64 i\nwrite64 n\nexit 0\n'
def oracle(n,a,b,c,i,fib):
    count=max(0,n-i)
    if count:
        p=((1,1,0),(1,0,0),(0,0,1)) if fib else ((3,1,7),(3,6,7),(0,0,1))
        v=(a,b,1)
        while count:
            if count&1:v=tuple(sum(row[j]*v[j] for j in range(3))&MASK for row in p)
            count>>=1
            if count:p=tuple(tuple(sum(p[j][k]*p[k][l] for k in range(3))&MASK for l in range(3)) for j in range(3))
        a,b=v[:2]
        if fib:c=b
        i=n
    return (0,pack((a,b,c,i,n)),b'')
def main():
    rng=random.Random(125125);checks=equal=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);cc=p/'cc';build(cc);src=p/'case.stc'
        def comp(label,flags,text):
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([cc,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,q.stderr
            return ex,q.stderr
        for fib in (False,True):
            text=source(fib)
            ex,log=comp('candidate',[*BASE,OPT,STATS],text)
            assert b'V125_CAYLEY sites=1' in log,log
            base,_=comp('base',BASE,text)
            ns={0,1,2,7,8,9,127,1048576,MASK}
            ns.update((1<<k)+d for k in range(64) for d in (-1,0,1) if 0<=(1<<k)+d<=MASK)
            ns.update(rng.getrandbits(64) for _ in range(128))
            for n in sorted(ns):
                for i in (0,1,n,MASK,rng.getrandbits(64)):
                    args=(n,rng.getrandbits(64),rng.getrandbits(64),rng.getrandbits(64),i)
                    want=oracle(*args,fib)
                    for exe in (ex,base):
                        q=subprocess.run([exe],input=pack(args),capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==want,(fib,args,exe,q,want)
                    checks+=1
            for flags in (['--no-opt'],[*BASE,'--no-opt']):
                a,_=comp('a',flags,text);b,log=comp('b',[*flags,OPT,STATS],text)
                assert b'V125_CAYLEY sites=0' in log and a.read_bytes()==b.read_bytes(),log
                equal+=1
        for text in (source(False).replace('a*3','a*4'),source(False).replace('b*5+a','b*5+a+1'),
                     source(True).replace('a+b','a+b+1'),source(True).replace('set b=c','set b=c+1')):
            a,_=comp('a',BASE,text);b,log=comp('b',[*BASE,OPT,STATS],text)
            assert b'V125_CAYLEY sites=0' in log and a.read_bytes()==b.read_bytes(),log
            equal+=1
        print('V125_CAYLEY_NATIVE',checks,'PASS',equal,'byte_equal',flush=True)
if __name__=='__main__':main()
