"""Independent binary matrix powers, relation verification, negative shape guards."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v113'))
from test_v113 import MASK,FLAGS,fixture,gf2_source
def build(path,old=False):
    src=R.parent/'firin-native-v113'/'firin_v113.c' if old else R/'firin_v114.c'
    subprocess.run([os.getenv('CC','cc'),*FLAGS,src,'-o',path],check=True)
def pack(v):return struct.pack('<'+'Q'*len(v),*v)
def step(x,ops):
    for right,k,xo in ops:
        y=x>>k if right else (x<<k)&MASK
        x=x^y if xo else y
    return x
def apply(m,x):
    y=0
    while x:
        k=(x&-x).bit_length()-1;y^=m[k];x&=x-1
    return y
def powers(ops):
    p=[[step(1<<k,ops) for k in range(64)]]
    for _ in range(63):p.append([apply(p[-1],x) for x in p[-1]])
    return p
def oracle(p,n,x):
    while n:
        k=(n&-n).bit_length()-1;x=apply(p[k],x);n&=n-1
    return x
def source(ops,multi=True):
    s='let n=input64\nlet i=input64\nlet x=input64\nwhile i<n\n'
    for right,k,xo in ops:
        s+='set x='+('x^' if xo else '')+f'{"shr64" if right else "shl64"}(x,{k})\n'
    return s+'set i=i+1\nend\nwrite64 x\n'+('write64 i\n' if multi else '')+'exit 0\n'
FIXED=[[(0,0,0)],[(0,0,1)],[(0,1,0)],[(1,63,0)],[(0,13,1)],[(1,7,1)],[(0,5,1),(1,3,1)],[(0,12,1),(1,25,1),(0,27,1)],[(1,21,1),(0,35,1),(1,4,1)],[(0,3,0),(1,5,1)],[(0,1,1),(1,1,1)],[(0,63,1),(1,63,1)]]
def main():
    rng=random.Random(114114);checks=compiled=proofs=byte_equal=0;degrees=[]
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc'
        def comp(text,label,flags,compiler=cc):
            nonlocal compiled
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,(text,q.stderr);compiled+=1
            return ex,q.stderr
        def report(log):
            m=re.search(rb'V114_REPORT loops=(\d+) bytes=(\d+) proofs=(\d+) min_degree=(\d+) max_degree=(\d+)',log);assert m,log
            return tuple(map(int,m.groups()))
        shapes=FIXED+[[tuple((rng.randrange(2),rng.randrange(64),rng.randrange(2))) for _ in range(k)] for k in range(2,9) for _ in range(2)]
        for ops in shapes:
            text=source(ops);ref,_=comp(text,'ref',['--no-opt'],old)
            ex,log=comp(text,'new',['--gf2-general-v114','--gf2-general-v114-stats'])
            loops,bs,pr,lo,hi=report(log);assert loops==1 and bs==2048 and pr==64 and 1<=lo==hi<=64,(ops,log)
            m=re.search(rb'V114_RELATION degree=(\d+) red=([0-9a-f]+) assignments=(\d+)',log);assert m
            d,red,k=int(m[1]),int(m[2],16),int(m[3]);assert d==lo and k==len(ops)
            # Independent check of emitted relation on all columns.
            for j in range(64):
                x=1<<j;y=0
                for k in range(d):
                    if (red>>k)&1:y^=x
                    x=step(x,ops)
                assert x==y,(ops,d,red,j)
                proofs+=1
            degrees.append(d);pows=powers(ops)
            ns=[0,1,2,7,63,64,65,127,1024,1<<20,1<<63,MASK-1,MASK]
            ns += [1<<k for k in range(64)]+[rng.getrandbits(64) for _ in range(24)]
            for n in ns:
                for i in (0,1,n,MASK):
                    for x in (0,MASK,rng.getrandbits(64)):
                        data=pack((n,i,x));expected=pack((oracle(pows,max(0,n-i),x),max(n,i)))
                        q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(ops,n,i,x,q,expected,log)
                        if max(0,n-i)<=127:
                            q=subprocess.run([ref],input=data,capture_output=True,timeout=5)
                            assert (q.returncode,q.stdout,q.stderr)==(0,expected,b'')
                        checks+=1
            for k in (0,7,15,23):
                q=subprocess.run([ex],input=b'x'*k,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(74,b'',b'');checks+=1
        base=source(FIXED[6])
        for text in (base.replace('set i=i+1','write64 x\nset i=i+1'),base.replace('set i=i+1','set i=i+2'),base.replace('set x=x^shl64(x,5)','set x=x^shl64(x,5)^n'),source([(0,3,1)]*9)):
            ref,_=comp(text,'ref',['--no-opt'],old);ex,log=comp(text,'fallback',['--gf2-general-v114','--gf2-general-v114-stats'])
            assert report(log)==(0,0,0,0,0),log
            for n in (0,1,7,127):
                data=pack((n,0,rng.getrandbits(64)));a,b=[subprocess.run([z],input=data,capture_output=True,timeout=5) for z in (ref,ex)]
                assert (a.returncode,a.stdout,a.stderr)==(b.returncode,b.stdout,b.stderr);checks+=1
        for text in (base,gf2_source()):
            for flags in ([],['--no-opt'],['--auto-v109'],['--gf2-adaptive-v113'],['--gf2-window-v111=4'],['--gf2-pclmul-v112']):
                a,_=comp(text,'old_explicit',flags,old);b,_=comp(text,'new_explicit',flags);assert a.read_bytes()==b.read_bytes();byte_equal+=1
            for flags in (['--no-opt'],['--gf2-v108'],['--gf2-window-v111=4'],['--gf2-pclmul-v112']):
                a,_=comp(text,'old_override',flags,old);b,log=comp(text,'new_override',[*flags,'--gf2-general-v114','--gf2-general-v114-stats'])
                assert report(log)[0]==0 and a.read_bytes()==b.read_bytes(),log;byte_equal+=1
        a,_=comp(gf2_source(),'canonical_old',['--gf2-adaptive-v113'],old);b,log=comp(gf2_source(),'canonical_new',['--gf2-general-v114','--gf2-general-v114-stats'])
        assert report(log)[0]==0 and a.read_bytes()==b.read_bytes();byte_equal+=1
        assert min(degrees)==1 and max(degrees)==64
        print('V114_NATIVE_REPORT',checks,'paired inputs PASS compiled',compiled,'relation_basis',proofs,'byte_equal',byte_equal,'degrees',degrees,flush=True)
if __name__=='__main__':main()
