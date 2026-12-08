"""V104 static affine powers: independent big-int oracle and exact fallback."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v103'))
from test_v103 import source as chain_source,oracle as chain_oracle,affine,fixture,MASK,FLAGS
def build(path,old=False):
    source=R.parent/'firin-native-v103'/'firin_v103.c' if old else R/'firin_v104.c'
    subprocess.run([os.getenv('CC','cc'),*FLAGS,source,'-o',path],check=True)
def source(copies,mult,bias,zero):
    text=chain_source(copies,mult,bias)
    if zero:text=text.replace(f'set t=t*{mult}+a*{bias}+b',f'set t=t*{mult}')
    return text
def oracle(copies,mult,bias,zero,v):
    if not zero:return chain_oracle(copies,mult,bias,v)
    n,b,a,t,i=v
    if n:
        t=(t+a+b if b==3 else t*mult)&MASK
        t=t*pow(mult,copies*n-1,1<<64)&MASK;b=4
    return struct.pack('<3Q',t,b,n)
def main():
    rng=random.Random(104104);checks=compiled=tables=bytes_total=zeros=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc'
        def compile_one(text,label,opts,compiler=cc):
            nonlocal compiled
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*opts],capture_output=True,timeout=60)
            assert q.returncode==0,(text,q.stderr);compiled+=1
            return ex,q.stderr
        for copies in (1,2,8,32):
            for mult in (0,1,2,3,19,MASK,1<<63,0x123456789abcdef):
                for zero in (True,False):
                    bias=rng.getrandbits(64);text=source(copies,mult,bias,zero)
                    ex,log=compile_one(text,'new',['--power-v104','--power-v104-stats'])
                    prev,_=compile_one(text,'prev',['--chain-v103'],old);ref,_=compile_one(text,'ref',['--no-opt'])
                    m=re.search(rb'V104_REPORT tables=(\d+) table_bytes=(\d+) zero_bias=(\d+)',log);assert m,log
                    count,bs,z=map(int,m.groups());assert count==int(mult not in (0,1)) and bs==count*(512 if zero else 1024) and z==count*zero,(copies,mult,zero,log)
                    tables+=count;bytes_total+=bs;zeros+=z
                    for n in (0,1,2,7,8,9,63,64,127,1024,1<<20,1<<63,MASK-1,MASK,*[rng.getrandbits(64) for _ in range(3)]):
                        v=(n,rng.choice((3,4,rng.getrandbits(64))),rng.getrandbits(64),rng.getrandbits(64),rng.getrandbits(64));data=struct.pack('<5Q',*v);expected=oracle(copies,mult,bias,zero,v)
                        for binary in (ex,prev,*([ref] if n<=1024 else [])):
                            q=subprocess.run([binary],input=data,capture_output=True,timeout=5)
                            assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(copies,mult,zero,v,binary,q,expected,log)
                        checks+=1
                    q=subprocess.run([ex],input=b'x'*39,capture_output=True,timeout=5);assert (q.returncode,q.stdout,q.stderr)==(74,b'',b'');checks+=1
        for name in ('cfg_backedge','cfg_loop','fib_compact','coupled_compact','dual_same'):
            text=fixture(name);a,_=compile_one(text,'old_default',[],old);b,_=compile_one(text,'new_default',[]);assert a.read_bytes()==b.read_bytes(),name
        print('V104_NATIVE_REPORT',checks,'paired inputs PASS compiled',compiled,'tables',tables,'table_bytes',bytes_total,'zero_bias',zeros,flush=True)
if __name__=='__main__':main()
