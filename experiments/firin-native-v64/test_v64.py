"""V64 physical single-block SSA lowering: native differential acceptance."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v63'))
import test_v63
import test_inherited
MASK=test_inherited.MASK
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v64.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def fixture(n,depth):
    names=list('abcdefghi')[:n]
    expr=names[-1]
    for j in range(depth):expr=names[j%n]+'+'+'('+expr+')'
    return ''.join('let '+x+'=input64\n' for x in names)+'let t=0\n'+'set t='+expr+'\nwrite64 t\nexit 0\n',names
def main():
    test_v63.main()
    rng=random.Random(64064)
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    checks=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        def compile_modes(source,extra=()):
            src.write_text(source);out=[]
            for j,flags in enumerate((mode,mode+['--ssa-native'],['--no-opt'])):
                ex=p/f'case{j}';ex.unlink(missing_ok=True)
                subprocess.run([c,src,'-o',ex,*flags,*extra],check=True);out.append(ex)
            return out
        def check(bins,data,status,wanted):
            nonlocal checks
            for ex in bins:
                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(status,wanted,b''),(data,q,wanted)
            checks+=1
        for n in (1,3,5,8):
            for depth in (0,3,7,15,31):
                source,names=fixture(n,depth);bins=compile_modes(source)
                if '--no-opt' not in mode:assert bins[0].read_bytes()!=bins[1].read_bytes()
                for _ in range(8):
                    v=[rng.getrandbits(64) for _ in names];data=struct.pack('<'+'Q'*n,*v)
                    expected=(v[-1]+sum(v[j%n] for j in range(depth)))&MASK
                    check(bins,data,0,struct.pack('<Q',expected))
                    check(bins,data[:-1],74,b'')
        for j in range(48):
            source='let a=input64\nlet b=input64\nlet t=a\n'
            ops=[(rng.choice('+-*^'),rng.choice('ab')) for _ in range(32)]
            source+=''.join('set t=t'+op+v+'\n' for op,v in ops)+'write64 t\nwrite64 a\nwrite64 b\nexit 0\n'
            bins=compile_modes(source)
            for _ in range(4):
                a,b=rng.getrandbits(64),rng.getrandbits(64);t=a
                for op,v in ops:
                    x=a if v=='a' else b
                    t={'+':lambda:t+x,'-':lambda:t-x,'*':lambda:t*x,'^':lambda:t^x}[op]()&MASK
                check(bins,struct.pack('<QQ',a,b),0,struct.pack('<3Q',t,a,b))
        bins=compile_modes('let a=input64\nwrite64 a\nwrite64 input64\nexit 0\n')
        check(bins,struct.pack('<Q',9),74,struct.pack('<Q',9))
        for ex in bins:
            with open('/dev/full','wb') as out:
                q=subprocess.run([ex],input=struct.pack('<QQ',7,8),stdout=out,stderr=subprocess.PIPE)
                assert q.returncode==74 and not q.stderr
        for source,data in [
            ('let n=input64\nlet i=0\nwhile i<n\nset i=i+1\nend\nwrite64 i\nexit 0\n',struct.pack('<Q',7)),
            ('let a=input64\nwrite64 a%7\nexit 0\n',struct.pack('<Q',8)),
            ('array a[4]\nlet k=input64\nwrite64 a[k]\nexit 0\n',struct.pack('<Q',0)),
            ('fn f(a)\nreturn a+1\nend\nlet n=input64\nwrite64 f(n)\nexit 0\n',struct.pack('<Q',3))]:
            bins=compile_modes(source);assert bins[0].read_bytes()==bins[1].read_bytes()
        bins=compile_modes(fixture(8,31)[0],('--bench-kernel',))
        data=struct.pack('<8Q',*range(8))
        for ex in bins:
            q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
            assert q.returncode==0 and not q.stderr and len(q.stdout)==16
            assert struct.unpack_from('<Q',q.stdout)[0]==7+sum(j%8 for j in range(31))
    print('V64_NATIVE_REPORT',checks,'differential cases, fallback, timed ABI and /dev/full PASS')
if __name__=='__main__':main()
