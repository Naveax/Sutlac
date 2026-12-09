"""V105 compressed affine tables and fallback, independent V104 oracle."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v104'))
from test_v104 import source,oracle,fixture,MASK,FLAGS
def build(path,old=False):
    src=R.parent/'firin-native-v104'/'firin_v104.c' if old else R/'firin_v105.c'
    subprocess.run([os.getenv('CC','cc'),*FLAGS,src,'-o',path],check=True)
def expected_bytes(a,zero):
    if a in (0,1):return 0
    g=1;n=0
    while n<64:
        if a%2==0 and a==0:break
        # parity changes only when original a even. For odd a,
        # square remains odd; choose identity by bias presence.
        if a%2 and (a==1 if zero else g==0):break
        n+=1;g=g*(a+1)&MASK;a=a*a&MASK
    return n*8
def main():
    rng=random.Random(105105);checks=compiled=tables=total=oldtotal=evens=fallback=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc'
        def compile_one(text,label,flags,compiler=cc):
            nonlocal compiled
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,(text,q.stderr);compiled+=1
            return ex,q.stderr
        def report(log):
            m=re.search(rb'V105_REPORT tables=(\d+) bytes=(\d+) old_bytes=(\d+) even=(\d+) fallback=(\d+)',log);assert m,log
            return tuple(map(int,m.groups()))
        for copies in (1,2,8,32):
            for mult in (0,1,2,3,19,1<<63,(1<<63)+1,MASK,MASK-1,0x123456789abcdef,*[rng.getrandbits(64) for _ in range(4)]):
                for zero in (True,False):
                    bias=rng.getrandbits(64);text=source(copies,mult,bias,zero)
                    ex,log=compile_one(text,'new',['--compress-v105','--compress-v105-stats'])
                    prev,_=compile_one(text,'prev',['--power-v104'],old)
                    ref,_=compile_one(text,'ref',['--no-opt'])
                    c,b,ob,e,f=report(log);want=expected_bytes(mult,zero)
                    assert (c,b,ob,e,f)==(int(bool(want)),want,(512 if zero else 1024)*int(bool(want)),int(bool(want) and mult%2==0),0),(copies,mult,zero,log,want)
                    tables+=c;total+=b;oldtotal+=ob;evens+=e
                    for n in (0,1,2,7,8,9,31,32,63,64,65,127,1024,1<<20,1<<63,MASK-1,MASK,*[rng.getrandbits(64) for _ in range(3)]):
                        v=(n,rng.choice((3,4,rng.getrandbits(64))),rng.getrandbits(64),rng.getrandbits(64),rng.getrandbits(64));data=struct.pack('<5Q',*v);expected=oracle(copies,mult,bias,zero,v)
                        for binary in (ex,prev,*([ref] if n<=1024 else [])):
                            q=subprocess.run([binary],input=data,capture_output=True,timeout=5)
                            assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(copies,mult,zero,v,binary,q,expected,log)
                        checks+=1
        text='let n=input64\nlet b=input64\nlet a=input64\nlet t=input64\nlet i=0\n'
        for k in range(20):
            text+=f'set i=0\nwhile i<n\nif b==3\nset t=t+a+b\nelse\nset t=t*{19+2*k}+a+b\nend\nset b=4\nset i=i+1\nend\nset a=a+1\n'
        text+='write64 t\nwrite64 b\nwrite64 i\nexit 0\n'
        ex,log=compile_one(text,'new',['--compress-v105','--compress-v105-stats']);ref,_=compile_one(text,'ref',['--no-opt'])
        c,b,ob,e,f=report(log);assert b<=4096 and f>0,(log,c,b,f);fallback+=f
        for n in (0,1,7,127,1024):
            data=struct.pack('<4Q',n,3,7,11)
            a,z=[subprocess.run([x],input=data,capture_output=True,timeout=5) for x in (ref,ex)]
            assert (a.returncode,a.stdout,a.stderr)==(z.returncode,z.stdout,z.stderr);checks+=1
        for name in ('cfg_backedge','cfg_loop','fib_compact','coupled_compact','dual_same'):
            text=fixture(name);a,_=compile_one(text,'old_default',[],old);b,_=compile_one(text,'new_default',[]);assert a.read_bytes()==b.read_bytes(),name
        print('V105_NATIVE_REPORT',checks,'paired inputs PASS compiled',compiled,'tables',tables,'bytes',total,'old_bytes',oldtotal,'even',evens,'fallback',fallback,flush=True)
if __name__=='__main__':main()
