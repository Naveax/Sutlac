"""V108 exact matrix oracle, portable native lowering and negative guards."""
import os,pathlib,random,re,struct,subprocess,tempfile
R=pathlib.Path(__file__).resolve().parent
MASK=(1<<64)-1
FLAGS=['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
def build(path,old=False):
    src=R.parent/'firin-native-v107'/'firin_v107.c' if old else R/'firin_v108.c'
    subprocess.run([os.getenv('CC','cc'),*FLAGS,src,'-o',path],check=True)
def step(x):
    x^=(x<<13)&MASK;x^=x>>7;x^=(x<<17)&MASK;return x
def apply(m,x):
    y=0
    while x:
        bit=x&-x;y^=m[bit.bit_length()-1];x^=bit
    return y
def compose(a,b):return [apply(a,x) for x in b]
def powers():
    p=[[step(1<<i) for i in range(64)]]
    for _ in range(63):p.append(compose(p[-1],p[-1]))
    return p
def oracle(p,n,x):
    for k in range(64):
        if n>>k&1:x=apply(p[k],x)
    return x
def source(multi=True):
    return ('let n=input64\nlet i=input64\nlet x=input64\nwhile i<n\n'
            'set x=x^shl64(x,13)\nset x=x^shr64(x,7)\nset x=x^shl64(x,17)\nset i=i+1\nend\n'
            +'write64 x\n'+('write64 i\n' if multi else '')+'exit 0\n')
def pack(*v):return struct.pack('<'+'Q'*len(v),*v)
def main():
    rng=random.Random(108108);pows=powers();checks=compiled=0
    assert all(oracle(pows,MASK,1<<i)==1<<i for i in range(64))
    for factor in (3,5,17,257,641,65537,6700417):
        assert any(oracle(pows,MASK//factor,1<<i)!=1<<i for i in range(64))
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc'
        def comp(text,label,flags,compiler=cc,success=True):
            nonlocal compiled
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True)
            assert (q.returncode==0)==success,(text,q.stderr);compiled+=1
            return ex,q.stderr
        def report(log):
            m=re.search(rb'V108_GF2 loops=(\d+) table_bytes=(\d+) emitted_bytes=(\d+) shift_ir=(\d+)',log);assert m,log
            return tuple(map(int,m.groups()))
        ref,_=comp(source(),'ref',['--no-opt']);ex,log=comp(source(),'new',['--gf2-v108','--gf2-v108-stats'])
        loops,bs,em,shift=report(log);assert loops==shift==1 and bs==1024 and em<=1536,log
        ns=[0,1,2,7,8,31,32,33,127,255,256,257,1024,1<<20,1<<40,1<<63,MASK-33,MASK-32,MASK-1,MASK]
        ns+=[rng.getrandbits(64) for _ in range(96)]
        for n in ns:
            for i in (0,1,n,MASK):
                for x in (0,1,MASK,rng.getrandbits(64)):
                    expected=pack(oracle(pows,max(0,n-i),x),max(n,i))
                    q=subprocess.run([ex],input=pack(n,i,x),capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(n,i,x,q,expected)
                    if max(0,n-i)<=1024:
                        q=subprocess.run([ref],input=pack(n,i,x),capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(0,expected,b'')
                    checks+=1
        for size in range(24):
            q=subprocess.run([ex],input=b'x'*size,capture_output=True,timeout=5)
            assert (q.returncode,q.stdout,q.stderr)==(74,b'',b'');checks+=1
        for text in (source().replace('x,7','x,8'),source().replace('x,17','x,16'),source().replace('set i=i+1','write64 x\nset i=i+1'),source().replace('set i=i+1','set i=i+2')):
            ref,_=comp(text,'ref',['--no-opt']);ex,log=comp(text,'new',['--gf2-v108','--gf2-v108-stats']);assert report(log)[0]==0,log
            for n in (0,1,7,127):
                data=pack(n,0,rng.getrandbits(64));a,b=[subprocess.run([z],input=data,capture_output=True,timeout=5) for z in (ref,ex)]
                assert (a.returncode,a.stdout,a.stderr)==(b.returncode,b.stdout,b.stderr);checks+=1
        for k in (0,1,31,32,63):
            text=f'let a=input64\nlet b=shl64(a,{k})\nlet c=shr64(a,{k})\nwrite64 b\nwrite64 c\nexit 0\n'
            ex,_=comp(text,'new',['--gf2-v108'])
            for a in (0,1,MASK,rng.getrandbits(64)):
                q=subprocess.run([ex],input=pack(a),capture_output=True)
                assert (q.returncode,q.stdout,q.stderr)==(0,pack(a<<k&MASK,a>>k),b'');checks+=1
        for text in ('write64 shl64(1,64)\nexit 0\n','write64 shr64(1,18446744073709551615)\nexit 0\n','write64 shl64(1,1+1)\nexit 0\n','write64 shl64(u8(1),1)\nexit 0\n'):
            comp(text,'bad',['--gf2-v108'],success=False)
        for text in ('exit 0\n','let a=input64\nwrite64 a\nexit 0\n','let n=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=t+i\nset i=i+1\nend\nwrite64 t\nexit 0\n'):
            for flags in ([],['--adaptive-v106'],['--startup-v107']):
                a,_=comp(text,'old_default',flags,old);b,_=comp(text,'new_default',[*flags,'--gf2-v108']);assert a.read_bytes()==b.read_bytes()
        print('V108_NATIVE_REPORT',checks,'paired inputs PASS compiled',compiled,'period basis',64,'factor proofs',7,'table_bytes',bs,'emitted',em,flush=True)
if __name__=='__main__':main()
