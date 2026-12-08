"""V103 repeated phase fusion: arbitrary precision exponent oracle."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v102'))
from test_v102 import affine,fixture,MASK,FLAGS
def build(path,old=False):
    source=R.parent/'firin-native-v102'/'firin_v102.c' if old else R/'firin_v103.c'
    subprocess.run([os.getenv('CC','cc'),*FLAGS,source,'-o',path],check=True)
def source(copies,mult,bias,separator='',first_reset=True):
    s='let n=input64\nlet b=input64\nlet a=input64\nlet t=input64\nlet i=input64\n'
    for j in range(copies):
        if j:s+=separator
        if j or first_reset:s+='set i=0\n'
        s+=f'while i<n\nif b==3\nset t=t+a+b\nelse\nset t=t*{mult}+a*{bias}+b\nend\nset b=4\nset i=i+1\nend\n'
    return s+'write64 t\nwrite64 b\nwrite64 i\nexit 0\n'
def oracle(copies,mult,bias,v):
    n,b,a,t,i=v
    if n:
        t=(t+a+b if b==3 else t*mult+a*bias+b)&MASK
        t=affine(copies*n-1,t,mult,(a*bias+4)&MASK)
        b=4
    return struct.pack('<3Q',t,b,n)
def main():
    rng=random.Random(103103);checks=compiled=groups=fused=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'old';build(cc);build(old,True);src=p/'case.stc'
        def compile_one(text,label,opts,compiler=cc):
            nonlocal compiled
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*opts],capture_output=True,timeout=60)
            assert q.returncode==0,(text,q.stderr);compiled+=1
            return ex,q.stderr
        def report(log):
            m=re.search(rb'V103_REPORT groups=(\d+) fused=(\d+)',log);assert m,log
            return tuple(map(int,m.groups()))
        for copies in (2,8,17,32):
            for mult,bias in ((0,1),(1,0),(2,7),(19,1),(MASK,3),(1<<63,MASK)):
                text=source(copies,mult,bias)
                ref,_=compile_one(text,'ref',['--no-opt']);prev,_=compile_one(text,'prev',['--phase-v102'],old)
                ex,log=compile_one(text,'new',['--chain-v103','--chain-v103-stats'])
                g,f=report(log);assert (g,f)==(1,copies),(copies,mult,log);groups+=g;fused+=f
                for n in (0,1,2,3,7,8,9,31,32,63,64,65,127,1024,1<<20,1<<63,MASK-1,MASK):
                    for b in (3,4,rng.getrandbits(64)):
                        v=(n,b,rng.getrandbits(64),rng.getrandbits(64),rng.getrandbits(64))
                        data=struct.pack('<5Q',*v);expected=oracle(copies,mult,bias,v)
                        for binary in (ex,prev,*([ref] if n<=1024 else [])):
                            q=subprocess.run([binary],input=data,capture_output=True,timeout=5)
                            assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(copies,mult,v,binary,q,expected,log)
                        checks+=1
        text=fixture('cfg_backedge');ref,_=compile_one(text,'ref',['--no-opt'])
        ex,log=compile_one(text,'new',['--chain-v103','--chain-v103-stats']);assert report(log)==(1,8),log
        for n in (0,1,7,127,1024,32749):
            data=struct.pack('<2Q',n,rng.getrandbits(64));a,b=[subprocess.run([x],input=data,capture_output=True,timeout=5) for x in (ref,ex)]
            assert (a.returncode,a.stdout,a.stderr)==(b.returncode,b.stdout,b.stderr);checks+=1
        for text in (source(2,19,1,'write64 t\n'),source(2,19,1,'set a=a+1\n'),source(2,19,1,first_reset=False)):
            ref,_=compile_one(text,'ref',['--no-opt']);ex,log=compile_one(text,'new',['--chain-v103','--chain-v103-stats']);assert report(log)==(0,0),log
            for n in (0,1,7,127):
                data=struct.pack('<5Q',n,3,7,11,9);a,b=[subprocess.run([x],input=data,capture_output=True,timeout=5) for x in (ref,ex)]
                assert (a.returncode,a.stdout,a.stderr)==(b.returncode,b.stdout,b.stderr);checks+=1
        for name in ('cfg_backedge','cfg_loop','fib_compact','coupled_compact'):
            text=fixture(name);a,_=compile_one(text,'old_default',[],old);b,_=compile_one(text,'new',[]);assert a.read_bytes()==b.read_bytes(),name
        print('V103_NATIVE_REPORT',checks,'paired inputs PASS compiled',compiled,'groups',groups,'fused',fused,flush=True)
if __name__=='__main__':main()
