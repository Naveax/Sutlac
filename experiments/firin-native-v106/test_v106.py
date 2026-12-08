"""V106 exact special cases, bounded portfolio and explicit/default identity."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v105'))
from test_v105 import source,oracle,fixture,MASK,FLAGS
def build(path,old=False):
    src=R.parent/'firin-native-v105'/'firin_v105.c' if old else R/'firin_v106.c'
    subprocess.run([os.getenv('CC','cc'),*FLAGS,src,'-o',path],check=True)
def main():
    rng=random.Random(106106);checks=compiled=0;totals=[0]*5
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc'
        def compile_one(text,label,flags,compiler=cc):
            nonlocal compiled
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,(text,q.stderr);compiled+=1
            return ex,q.stderr
        def report(log):
            m=re.search(rb'V106_REPORT direct=(\d+) scalar=(\d+) table=(\d+) bytes=(\d+) rejected=(\d+)',log);assert m,log
            return tuple(map(int,m.groups()))
        for copies in (1,2,8,32):
            for mult in (0,1,2,3,19,1<<63,(1<<63)+1,(1<<32)+1,(7<<32)+1,MASK,MASK-1,0x123456789abcdef,*[rng.getrandbits(64) for _ in range(4)]):
                for zero in (True,False):
                    bias=rng.getrandbits(64);text=source(copies,mult,bias,zero)
                    ex,log=compile_one(text,'new',['--adaptive-v106','--adaptive-v106-stats'])
                    prev,_=compile_one(text,'prev',['--compress-v105'],old)
                    ref,_=compile_one(text,'ref',['--no-opt'])
                    d,s,tab,bs,r=report(log)
                    assert d+s+tab==int(mult not in (0,1)),(copies,mult,zero,log)
                    special=mult not in (0,1) and (mult==MASK or ((mult-1)**2&MASK)==0)
                    assert d==int(special) and (not tab or mult%2==0) and bs<=512,(copies,mult,zero,log)
                    totals=[a+b for a,b in zip(totals,(d,s,tab,bs,r))]
                    for n in (0,1,2,7,8,9,31,32,63,64,65,127,1024,1<<20,1<<63,MASK-1,MASK,*[rng.getrandbits(64) for _ in range(3)]):
                        v=(n,rng.choice((3,4,rng.getrandbits(64))),rng.getrandbits(64),rng.getrandbits(64),rng.getrandbits(64));data=struct.pack('<5Q',*v);expected=oracle(copies,mult,bias,zero,v)
                        for binary in (ex,prev,*([ref] if n<=1024 else [])):
                            q=subprocess.run([binary],input=data,capture_output=True,timeout=5)
                            assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(copies,mult,zero,v,binary,q,expected,log)
                        checks+=1
                    q=subprocess.run([ex],input=b'x'*39,capture_output=True,timeout=5);assert (q.returncode,q.stdout,q.stderr)==(74,b'',b'');checks+=1
        for name in ('cfg_backedge','cfg_loop','fib_compact','coupled_compact','dual_same'):
            text=fixture(name)
            for flags in ([],['--no-opt'],['--chain-v103'],['--power-v104'],['--compress-v105']):
                a,_=compile_one(text,'old_default',flags,old);b,_=compile_one(text,'new_default',flags);assert a.read_bytes()==b.read_bytes(),(name,flags)
        assert all(totals[i] for i in range(3)),totals
        print('V106_NATIVE_REPORT',checks,'paired inputs PASS compiled',compiled,'direct',totals[0],'scalar',totals[1],'table',totals[2],'bytes',totals[3],'rejected',totals[4],flush=True)
if __name__=='__main__':main()
