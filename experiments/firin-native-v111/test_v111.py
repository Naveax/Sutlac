"""V111 independent matrix oracle, full-width window boundaries and fallback."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v109'))
from test_v109 import powers,oracle,gf2_source,MASK,FLAGS,fixture
def build(path,old=False):
    src=R.parent/'firin-native-v109'/'firin_v109.c' if old else R/'firin_v111.c'
    subprocess.run([os.getenv('CC','cc'),*FLAGS,src,'-o',path],check=True)
def pack(v):return struct.pack('<'+'Q'*len(v),*v)
def main():
    rng=random.Random(111111);pows=powers();checks=compiled=byte_equal=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc'
        def comp(text,label,flags,compiler=cc):
            nonlocal compiled
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,(text,q.stderr);compiled+=1
            return ex,q.stderr
        def report(log):
            m=re.search(rb'V111_REPORT width=(\d+) tables=(\d+) bytes=(\d+)',log);assert m,log
            return tuple(map(int,m.groups()))
        text=gf2_source();base,_=comp(text,'base',['--auto-v109'],old);bins=[base]
        for w in (2,4):
            ex,log=comp(text,f'new{w}',[f'--gf2-window-v111={w}','--gf2-window-v111-stats'])
            assert report(log)==(w,1,2048 if w==2 else 4096),log;bins.append(ex)
        ns={0,1,8,32,255,256,257,1024,32749,1<<20,1<<40,MASK-33,MASK-32,MASK-1,MASK}
        ns.update(1<<i for i in range(64));ns.update(MASK^(1<<i) for i in range(64))
        ns.update(d<<i for i in range(0,64,4) for d in (3,5,7,15))
        ns.update(rng.getrandbits(64) for _ in range(64))
        for n in sorted(ns):
            for i in (0,1,n,MASK):
                for x in (0,1,MASK,rng.getrandbits(64)):
                    data=pack((n,i,x));expected=pack((oracle(pows,max(0,n-i),x),max(n,i)))
                    for ex in bins:
                        q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(n,i,x,ex,q,expected)
                    checks+=1
        for ex in bins:
            for k in range(24):
                q=subprocess.run([ex],input=b'x'*k,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(74,b'',b'')
                checks+=1
        for text in (gf2_source().replace('x,7','x,8'),gf2_source().replace('set i=i+1','write64 x\nset i=i+1')):
            ref,_=comp(text,'ref',['--no-opt'],old)
            for w in (2,4):
                ex,log=comp(text,'fallback',[f'--gf2-window-v111={w}','--gf2-window-v111-stats'])
                assert report(log)==(w,0,0),log
                for n in (0,1,7,127):
                    data=pack((n,0,rng.getrandbits(64)));a,b=[subprocess.run([x],input=data,capture_output=True,timeout=5) for x in (ref,ex)]
                    assert (a.returncode,a.stdout,a.stderr)==(b.returncode,b.stdout,b.stderr);checks+=1
        text=gf2_source()
        for flags in ([],['--auto-v109'],['--gf2-v108'],['--no-opt']):
            a,_=comp(text,'old_explicit',flags,old);b,_=comp(text,'new_explicit',flags);assert a.read_bytes()==b.read_bytes();byte_equal+=1
        for flags in (['--no-opt'],['--gf2-v108']):
            a,_=comp(text,'old_disabled',flags,old);b,log=comp(text,'new_disabled',[*flags,'--gf2-window-v111=4','--gf2-window-v111-stats'])
            assert report(log)==(4,0,0) and a.read_bytes()==b.read_bytes();byte_equal+=1
        for name in ('cfg_backedge','coupled_compact','dual_same','constant'):
            text=fixture(name);a,_=comp(text,'old_auto',['--auto-v109'],old);b,_=comp(text,'new_auto',['--gf2-window-v111=4']);assert a.read_bytes()==b.read_bytes();byte_equal+=1
        print('V111_NATIVE_REPORT',checks,'paired inputs PASS compiled',compiled,'byte_equal',byte_equal,'exponents',len(ns),flush=True)
if __name__=='__main__':main()
