"""V124 runtime remainder emitted cycle path; full live-state oracle."""
import os,pathlib,random,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v116'))
from test_v116 import build,pack,MASK
BASE=['--auto-v109']
OPT='--mod-cycle-v124'
STATS=OPT+'-stats'
SRC='let n=input64\nlet a=input64\nlet m=input64\nlet i=input64\nlet t=input64\nwhile i<n\nset t=((t^a)+i)%m\nset i=i+1\nend\nwrite64 t\nwrite64 i\nwrite64 a\nwrite64 m\nwrite64 n\nexit 0\n'
def step(t,a,i,m):return (((t^a)+i)&MASK)%m
def direct(n,a,m,i,t):
    if i<n and m==0:return (75,b'',b'')
    while i<n:t=step(t,a,i,m);i+=1
    return (0,pack((t,i,a,m,n)),b'')
def oracle(n,a,m,i,t):
    if i>=n or not m:return direct(n,a,m,i,t)
    t=step(t,a,i,m);i+=1
    count=(n-i)//m
    mapping=[]
    for j in range(m):
        x=j
        for k in range(m):x=step(x,a,i+k,m)
        mapping.append(x)
    q=count
    while q:
        if q&1:t=mapping[t]
        q>>=1
        if q:mapping=[mapping[x] for x in mapping]
    i+=count*m
    return direct(n,a,m,i,t)
def main():
    rng=random.Random(124124);checks=equal=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);cc=p/'cc';build(cc);src=p/'case.stc'
        def comp(label,flags,text=SRC):
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([cc,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,q.stderr
            return ex,q.stderr
        ex,log=comp('candidate',[*BASE,OPT,STATS]);assert b'V124_MOD_CYCLE sites=1' in log,log
        base,_=comp('base',BASE)
        for m in (0,1,2,3,5,6,7,8,9,10,11,17,257,65537,1<<63,MASK):
            for trips in (0,1,255,256,257,511,1024):
                for j in range(8):
                    i=rng.getrandbits(64) if j%2 else rng.randrange(65536)
                    n=min(MASK,i+trips);a=rng.getrandbits(63 if j%2==0 else 64);t=rng.getrandbits(64)
                    args=(n,a,m,i,t);want=direct(*args)
                    for exe in (ex,base):
                        q=subprocess.run([exe],input=pack(args),capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==want,(args,exe,q,want)
                    checks+=1
        for m in (3,5,6,7,9,10):
            for j in range(32):
                a=rng.getrandbits(60);n=MASK-a-15-rng.randrange(65536);i=rng.randrange(65536);t=rng.getrandbits(64)
                args=(n,a,m,i,t);want=oracle(*args)
                q=subprocess.run([ex],input=pack(args),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==want,(args,q,want)
                checks+=1
        # Literal counterpart keeps the input divisor live but unused
        # by the recurrence. This exercises RDI scratch and all live outputs.
        for m in (3,5,6,7,9,10):
            text=SRC.replace('%m','%'+str(m))
            ex,log=comp('const',[*BASE,OPT,STATS],text)
            assert b'V124_MOD_CYCLE sites=1' in log,log
            base,_=comp('const-base',BASE,text)
            for trips in (0,1,255,256,257,1024):
                for j in range(16):
                    i=rng.getrandbits(64) if j%2 else rng.randrange(65536)
                    n=min(MASK,i+trips);a=rng.getrandbits(63 if j%2==0 else 64);t=rng.getrandbits(64)
                    args=(n,a,m,i,t);want=direct(*args)
                    for exe in (ex,base):
                        q=subprocess.run([exe],input=pack(args),capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==want,(m,args,exe,q,want)
                    checks+=1
            for j in range(32):
                a=rng.getrandbits(60);n=MASK-a-15-rng.randrange(65536);i=rng.randrange(65536);t=rng.getrandbits(64)
                args=(n,a,m,i,t);want=oracle(*args)
                q=subprocess.run([ex],input=pack(args),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==want,(args,q,want)
                checks+=1
        for m in (0,1,2,4,8,11,257,65537):
            text=SRC.replace('%m','%'+str(m))
            a,_=comp('a',BASE,text);b,log=comp('b',[*BASE,OPT,STATS],text)
            assert b'V124_MOD_CYCLE sites=0' in log and a.read_bytes()==b.read_bytes(),(m,log)
            equal+=1
        # Strict matcher and disabled-mode preservation.
        for flags in ([],['--no-opt'],[*BASE,'--no-opt']):
            a,_=comp('a',flags);b,log=comp('b',[*flags,OPT,STATS])
            assert b'V124_MOD_CYCLE sites=0' in log and a.read_bytes()==b.read_bytes(),(flags,log)
            equal+=1
        for text in (SRC.replace('t^a','t^i'),SRC.replace('set i=i+1','set i=i+2'),
                     SRC.replace('set t=((t^a)+i)%m','set t=((t^a)+i)%m\nwrite64 t')):
            a,_=comp('a',BASE,text);b,log=comp('b',[*BASE,OPT,STATS],text)
            assert b'V124_MOD_CYCLE sites=0' in log and a.read_bytes()==b.read_bytes(),log
            equal+=1
        print('V124_MOD_CYCLE_NATIVE',checks,'PASS',equal,'byte_equal',flush=True)
if __name__=='__main__':main()
