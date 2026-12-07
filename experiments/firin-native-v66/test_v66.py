"""V66 exact array alias/forwarding and trap-order oracle."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v65'))
import test_v65
import test_inherited
MASK=test_inherited.MASK
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v66.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
BASE='array a[16]\narray b[16]\nlet k=input64\nlet l=input64\nlet v=input64\nlet w=input64\nlet t=0\n'
def main():
    test_v65.main()
    rng=random.Random(66066)
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    checks=forwarded=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        def compile_modes(source,extra=()):
            nonlocal forwarded
            src.write_text(source);bins=[]
            for j,opts in enumerate(([],['--ssa-memory','--ssa-memory-stats'],['--ssa-memory','--no-ssa-forward','--ssa-memory-stats'],['--ssa-memory','--ssa-schedule'],['--no-opt'])):
                ex=p/f'case{j}';ex.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',ex,*mode,*opts,*extra],capture_output=True)
                assert q.returncode==0,(q.stderr,source)
                if j in (1,2) and '--no-opt' not in mode:
                    m=re.search(rb'SSA_MEMORY loads=(\d+) stores=(\d+) forwarded=(\d+)',q.stderr)
                    assert m,q.stderr
                    n,s,f=map(int,m.groups())
                    if j==2:assert f==0
                    else:forwarded+=f
                else:assert not q.stderr
                bins.append(ex)
            return bins
        def check(bins,data,status,wanted):
            nonlocal checks
            for ex in bins:
                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(status,wanted,b''),(q,wanted,data)
            checks+=1
        for j in range(64):
            ops=[]
            for _ in range(18):
                ops.append((rng.choice('ssrr'),rng.choice('ab'),rng.choice(('k','l','0','1','15','16')),rng.choice(('v','w'))))
            source=BASE+''.join(f'set {a}[{ix}]={v}\n' if op=='s' else f'set t=t^{a}[{ix}]\n' for op,a,ix,v in ops)+'write64 t\nexit 0\n'
            bins=compile_modes(source)
            for k,l in ((0,0),(0,1),(1,0),(15,15),(16,0),(0,16),(MASK,1),(3,7)):
                v,w=rng.getrandbits(64),rng.getrandbits(64);env={'k':k,'l':l,'v':v,'w':w}
                cells={'a':[0]*16,'b':[0]*16};t=status=0
                for op,a,ix,val in ops:
                    i=env[ix] if ix in env else int(ix)
                    if i>=16:status=76;break
                    if op=='s':cells[a][i]=env[val]
                    else:t^=cells[a][i]
                check(bins,struct.pack('<4Q',k,l,v,w),status,b'' if status else struct.pack('<Q',t))
        source=BASE+'set a[k]=v\nset b[k]=w\nset t=a[k]+a[k]+b[k]\nwrite64 t\nset a[l]=w\nwrite64 a[k]\nexit 0\n'
        bins=compile_modes(source)
        for k,l in ((1,1),(1,2),(1,16),(16,1)):
            data=struct.pack('<4Q',k,l,7,9)
            if k>=16:check(bins,data,76,b'')
            elif l>=16:check(bins,data,76,struct.pack('<Q',23))
            else:check(bins,data,0,struct.pack('<2Q',23,9 if k==l else 7))
        bins=compile_modes(BASE+'set a[0]=v\nset a[1]=w\nset t=a[0]+a[0]+a[1]\nwrite64 t\nexit 0\n',('--bench-kernel',))
        for ex in bins:
            q=subprocess.run([ex],input=struct.pack('<4Q',0,1,7,9),capture_output=True,timeout=5)
            assert q.returncode==0 and not q.stderr and len(q.stdout)==16 and q.stdout[:8]==struct.pack('<Q',23)
        if '--no-opt' not in mode:assert forwarded>0
    print('V66_MEMORY_REPORT',checks,'differential cases,',forwarded,'forwarded loads, timed ABI PASS')
if __name__=='__main__':main()
