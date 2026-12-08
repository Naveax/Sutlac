"""V115 lazy hardware cache, full-width matrix oracle and mode precedence."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v109'))
from test_v109 import powers,oracle,gf2_source,MASK,FLAGS,fixture
def build(path,old=False):
    src=R.parent/'firin-native-v114'/'firin_v114.c' if old else R/'firin_v115.c'
    subprocess.run([os.getenv('CC','cc'),*FLAGS,src,'-o',path],check=True)
def pack(v):return struct.pack('<'+'Q'*len(v),*v)
def source(copies,pad=0,multi=True):
    text=''.join(f'let p{i}=input64\n' for i in range(pad))+'let n=input64\nlet i=input64\nlet x=input64\n'
    for j in range(copies):
        if j:text+='set i=0\n'
        text+='while i<n\nset x=x^shl64(x,13)\nset x=x^shr64(x,7)\nset x=x^shl64(x,17)\nset i=i+1\nend\n'
    if multi:text+=''.join(f'write64 p{i}\n' for i in range(pad))
    return text+'write64 x\n'+('write64 i\n' if multi else '')+'exit 0\n'
def expected(pows,copies,n,i,x):
    # exact period; first trip count may be zero, later resets to zero.
    return oracle(pows,(max(0,n-i)+(copies-1)*n)%MASK,x),n if copies>1 else max(i,n)
def main():
    rng=random.Random(115115);pows=powers();checks=compiled=byte_equal=sites=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,True);src=p/'case.stc'
        def comp(text,label,flags,compiler=cc):
            nonlocal compiled
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,(text,q.stderr);compiled+=1
            return ex,q.stderr
        def report(log):
            m=re.search(rb'V115_REPORT active=(\d+) sites=(\d+) slot_bytes=(\d+) masked=(\d+)',log);assert m,log
            return tuple(map(int,m.groups()))
        for copies in (1,2,4,8):
            for pad in (0,6):
                text=source(copies,pad);prev,_=comp(text,'prev',['--gf2-pclmul-v112'],old);bins=[prev]
                for mask in (False,True):
                    ex,log=comp(text,'new'+str(mask),['--gf2-cache-v115'+('-mask' if mask else ''),'--gf2-cache-v115-stats'])
                    assert report(log)==(1,copies,8,int(mask)),(copies,pad,log)
                    sites+=copies;bins.append(ex)
                ns=[0,1,8,32,255,256,257,1024,32749,1<<20,1<<40,1<<63,MASK-33,MASK-32,MASK-1,MASK,0x5555555555555555,0xf0f0f0f0f0f0f0f0]
                ns += [1<<k for k in (7,8,15,16,31,32,47,63)]+[(1<<k)-1 for k in (7,8,9,15,16,31,32,63)]+[rng.getrandbits(64) for _ in range(16)]
                for n in ns:
                    for i in (0,1,n,MASK):
                        for x in (0,MASK,rng.getrandbits(64)):
                            prefix=tuple(rng.getrandbits(64) for _ in range(pad));data=pack((*prefix,n,i,x))
                            want=pack((*prefix,*expected(pows,copies,n,i,x)))
                            for ex in bins:
                                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                                assert (q.returncode,q.stdout,q.stderr)==(0,want,b''),(copies,pad,n,i,x,ex,q,want)
                            checks+=1
                for k in range((pad+3)*8):
                    for ex in bins:
                        q=subprocess.run([ex],input=b'x'*k,capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(74,b'',b'')
                    checks+=1
        # Cache must not overlap array storage or call argument slots.
        # Array syntax is tested separately by existing fixtures; the
        # isolated shift program below retains a live function call.
        text='fn f(a,b)\nreturn a+b\nend\n'+source(4).replace('write64 x','set x=f(x,n)\nwrite64 x')
        prev,_=comp(text,'call_prev',['--gf2-pclmul-v112'],old);ex,log=comp(text,'call_new',['--gf2-cache-v115','--gf2-cache-v115-stats'])
        assert report(log)==(1,4,8,0),log
        for n in (0,1,32749,0x5555555555555555,MASK):
            v=(n,0,rng.getrandbits(64));want,i=expected(pows,4,*v);want=pack(((want+n)&MASK,i))
            for binary in (prev,ex):
                q=subprocess.run([binary],input=pack(v),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(0,want,b'')
            checks+=1
        for text in (source(1).replace('x,7','x,8'),source(1).replace('set i=i+1','write64 x\nset i=i+1')):
            a,_=comp(text,'ref',['--gf2-pclmul-v112'],old);b,log=comp(text,'fallback',['--gf2-cache-v115','--gf2-cache-v115-stats'])
            assert report(log)==(0,0,0,0) and a.read_bytes()==b.read_bytes(),log;byte_equal+=1
        text=source(2)
        for flags in ([],['--auto-v109'],['--gf2-v108'],['--no-opt'],['--gf2-window-v111=4'],['--gf2-pclmul-v112'],['--gf2-adaptive-v113'],['--gf2-general-v114']):
            a,_=comp(text,'old_explicit',flags,old);b,_=comp(text,'new_explicit',flags);assert a.read_bytes()==b.read_bytes();byte_equal+=1
        for flags in (['--no-opt'],['--gf2-v108'],['--gf2-window-v111=4'],['--gf2-pclmul-v112'],['--gf2-pclmul-v112-mask'],['--gf2-adaptive-v113'],['--gf2-general-v114']):
            a,_=comp(text,'old_override',flags,old);b,log=comp(text,'new_override',[*flags,'--gf2-cache-v115','--gf2-cache-v115-stats'])
            assert report(log)==(0,0,0,0) and a.read_bytes()==b.read_bytes(),(flags,log);byte_equal+=1
        for name in ('cfg_backedge','coupled_compact','dual_same','constant'):
            text=fixture(name);a,_=comp(text,'old_auto',['--auto-v109'],old);b,_=comp(text,'new_auto',['--gf2-cache-v115']);assert a.read_bytes()==b.read_bytes();byte_equal+=1
        print('V115_NATIVE_REPORT',checks,'paired inputs PASS compiled',compiled,'byte_equal',byte_equal,'cache_sites',sites,'host_pclmul',int('pclmulqdq' in pathlib.Path('/proc/cpuinfo').read_text().split('\n\n')[0].split()),flush=True)
if __name__=='__main__':main()
