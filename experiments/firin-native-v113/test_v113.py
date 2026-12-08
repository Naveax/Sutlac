"""V113 matrix oracle, exact SWAR window count and explicit mode identity."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v112'))
from test_v112 import powers,oracle,gf2_source,MASK,FLAGS,fixture
def build(path,old=False):
    src=R.parent/'firin-native-v112'/'firin_v112.c' if old else R/'firin_v113.c'
    subprocess.run([os.getenv('CC','cc'),*FLAGS,src,'-o',path],check=True)
def pack(v):return struct.pack('<'+'Q'*len(v),*v)
def windows(e):return sum(bool((e>>j)&15) for j in range(0,64,4))
def swar(e):
    e|=e>>1;e|=e>>2;e&=0x1111111111111111
    e=(e+(e>>4))&0x0303030303030303
    return ((e*0x0101010101010101)&MASK)>>56
def main():
    rng=random.Random(113113);pows=powers();checks=compiled=byte_equal=math=0
    for x in [0,MASK,*[1<<k for k in range(64)],*[rng.getrandbits(64) for _ in range(8192)]]:
        assert swar(x)==windows(x) and swar(MASK^x)==windows(MASK^x);math+=2
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc'
        def comp(text,label,flags,compiler=cc):
            nonlocal compiled
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,(text,q.stderr);compiled+=1
            return ex,q.stderr
        def report(log):
            m=re.search(rb'V113_REPORT selectors=(\d+) budget_fallback=(\d+) window_bytes=(\d+)',log);assert m,log
            return tuple(map(int,m.groups()))
        for pad in (0,6):
            text=''.join(f'let p{i}=input64\n' for i in range(pad))+gf2_source()
            if pad:text=text.replace('write64 x\n',''.join(f'write64 p{i}\n' for i in range(pad))+'write64 x\n')
            prev,_=comp(text,'prev',['--gf2-window-v111=4'],old)
            ex,log=comp(text,'new',['--gf2-adaptive-v113','--gf2-adaptive-v113-stats'])
            assert report(log)==(1,0,4096),log
            ns={0,1,8,32,255,256,257,1024,32749,1<<20,1<<40,MASK-33,MASK-32,MASK-1,MASK,0xfffff11111111111,0x00000eeeeeeeeeee,0x5555555555555555,0xf0f0f0f0f0f0f0f0}
            ns.update(1<<k for k in range(64));ns.update(MASK^(1<<k) for k in range(64))
            ns.update(d<<k for k in range(0,64,4) for d in (3,5,7,15));ns.update(rng.getrandbits(64) for _ in range(96))
            for n in sorted(ns):
                for i in (0,1,n,MASK):
                    for x in (0,1,MASK,rng.getrandbits(64)):
                        prefix=tuple(rng.getrandbits(64) for _ in range(pad))
                        data=pack((*prefix,n,i,x));expected=pack((*prefix,oracle(pows,max(0,n-i),x),max(n,i)))
                        for binary in (prev,ex):
                            q=subprocess.run([binary],input=data,capture_output=True,timeout=5)
                            assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(pad,n,i,x,binary,q,expected)
                        checks+=1
            for k in range((pad+3)*8):
                q=subprocess.run([ex],input=b'x'*k,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(74,b'',b'');checks+=1
        text=gf2_source()
        for flags in ([],['--auto-v109'],['--gf2-v108'],['--no-opt'],['--gf2-window-v111=2'],['--gf2-window-v111=4'],['--gf2-pclmul-v112'],['--gf2-pclmul-v112-mask']):
            a,_=comp(text,'old_explicit',flags,old);b,_=comp(text,'new_explicit',flags);assert a.read_bytes()==b.read_bytes();byte_equal+=1
        for flags in (['--no-opt'],['--gf2-v108'],['--gf2-window-v111=2'],['--gf2-window-v111=4'],['--gf2-pclmul-v112'],['--gf2-pclmul-v112-mask']):
            a,_=comp(text,'old_override',flags,old)
            b,log=comp(text,'new_override',[*flags,'--gf2-adaptive-v113','--gf2-adaptive-v113-stats'])
            assert report(log)[0]==0 and a.read_bytes()==b.read_bytes(),(flags,log);byte_equal+=1
        for text in (gf2_source().replace('x,7','x,8'),gf2_source().replace('set i=i+1','write64 x\nset i=i+1')):
            a,_=comp(text,'ref',['--no-opt'],old);b,log=comp(text,'fallback',['--gf2-adaptive-v113','--gf2-adaptive-v113-stats'])
            assert report(log)==(0,0,0),log
            for n in (0,1,7,127):
                data=pack((n,0,rng.getrandbits(64)));q,z=[subprocess.run([binary],input=data,capture_output=True,timeout=5) for binary in (a,b)]
                assert (q.returncode,q.stdout,q.stderr)==(z.returncode,z.stdout,z.stderr);checks+=1
        for name in ('cfg_backedge','coupled_compact','dual_same','constant'):
            text=fixture(name);a,_=comp(text,'old_auto',['--auto-v109'],old);b,_=comp(text,'new_auto',['--gf2-adaptive-v113']);assert a.read_bytes()==b.read_bytes();byte_equal+=1
        print('V113_NATIVE_REPORT',checks,'paired inputs PASS compiled',compiled,'byte_equal',byte_equal,'SWAR checks',math,flush=True)
if __name__=='__main__':main()
