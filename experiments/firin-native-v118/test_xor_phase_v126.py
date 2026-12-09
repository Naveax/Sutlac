"""R09 restricted XOR-affine phase emitted-code differential gate."""
import pathlib,random,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v116'))
from test_v116 import build,pack,MASK
BASE=['--auto-v109','--floor-v116-period-adapt12','--gf2-fuse-sparse-v116']
OPT='--xor-phase-v126'
STATS=OPT+'-stats'
H=1<<63
def source(m):
    return ('let n=input64\nlet a=input64\nlet i=input64\nlet t=input64\n'
            'while i<n\nset t=(t^a)*'+str(m)+'+i\nset i=i+1\nend\n'
            'write64 t\nwrite64 i\nwrite64 n\nwrite64 a\nexit 0\n')
def direct(n,a,i,t,m):
    while i<n:t=(((t^a)*m)+i)&MASK;i+=1
    return (0,pack((t,i,n,a)),b'')
def oracle(n,a,i,t,m):
    if i>=n:return direct(n,a,i,t,m)
    def mm(x,y):return tuple(tuple(sum(x[j][k]*y[k][l] for k in range(3))&MASK for l in range(3)) for j in range(3))
    q=(n-i)//16
    maps=[]
    for s in range(16):
        p=i&15;A=((1,0,0),(0,1,0),(0,0,1))
        for _ in range(16):
            A=mm(((m,1,(((s^a)-s)*m)&MASK),(0,1,1),(0,0,1)),A)
            s=((s^a)*m+p)&15;p=(p+1)&15
        maps.append((s,A))
    v=(t,i,1)
    while q:
        if q&1:
            _,A=maps[v[0]&15];v=tuple(sum(row[j]*v[j] for j in range(3))&MASK for row in A)
        q>>=1
        if q:maps=[(maps[s][0],mm(maps[s][1],A)) for s,A in maps]
    return direct(n,a,v[1],v[0],m)
def main():
    rng=random.Random(126126);checks=equal=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);cc=p/'cc';build(cc);src=p/'case.stc'
        def comp(label,flags,text):
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([cc,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,q.stderr
            return ex,q.stderr
        for m in (1,3,7,45,81,1099511628211,MASK,0,2,6,24):
            text=source(m);ex,log=comp('candidate',[*BASE,OPT,STATS],text);base,_=comp('base',BASE,text)
            sites=int(m&1);assert f'V126_XOR_PHASE sites={sites}'.encode() in log,log
            if not sites:
                assert ex.read_bytes()==base.read_bytes();equal+=1
            for key in (0,1,3,7,13,15,H,H|13,16,H|16,MASK,rng.getrandbits(64)):
                for trips in (0,1,1023,1024,1025,32749):
                    i=rng.randrange(65536);n=i+trips;t=rng.getrandbits(64);args=(n,key,i,t)
                    want=direct(*args,m)
                    for exe in (ex,base):
                        q=subprocess.run([exe],input=pack(args),capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==want,(m,args,exe,q,want)
                    checks+=1
            if sites:
                for _ in range(32):
                    key=rng.randrange(1,16)|(rng.randrange(2)*H);i=rng.randrange(65536);n=MASK-rng.randrange(65536);t=rng.getrandbits(64);args=(n,key,i,t)
                    want=oracle(*args,m)
                    q=subprocess.run([ex],input=pack(args),capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout,q.stderr)==want,(m,args,q,want)
                    checks+=1
        for flags in (['--no-opt'],[*BASE,'--no-opt']):
            a,_=comp('a',flags,source(45));b,log=comp('b',[*flags,OPT,STATS],source(45))
            assert b'V126_XOR_PHASE sites=0' in log and a.read_bytes()==b.read_bytes(),log
            equal+=1
        print('V126_XOR_PHASE_NATIVE',checks,'PASS',equal,'byte_equal',flush=True)
if __name__=='__main__':main()
