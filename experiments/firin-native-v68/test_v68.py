"""V68 dynamic bounds, unsigned wrap, vector tails and trap ordering."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v67'))
import test_v67
import test_inherited
MASK=test_inherited.MASK
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v68.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def fixture(length,op,literal=False):
    return (f'array a[{length}]\nlet n=input64\nlet i=input64\nlet x=input64\nlet y=input64\nlet t=input64\nlet j=0\n'
            f'while j<{length}\nset a[j]=j*x+y\nset j=j+1\nend\n'
            f'while i<{"%d"%length if literal else "n"}\nset t=t{op}a[i]\nset i=i+1\nend\n')
def oracle(length,op,start,bound,x,y,t):
    if start<bound and bound>length:return 76,b''
    for i in range(start,bound):
        v=(i*x+y)&MASK
        t=((t+v)&MASK) if op=='+' else t^v
    return 0,struct.pack('<QQ',t,max(start,bound))
def main():
    test_v67.main()
    rng=random.Random(68068)
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    checks=negative=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        def compile_modes(source,variants):
            src.write_text(source);bins=[]
            for j,opts in enumerate(variants):
                ex=p/f'case{j}';ex.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',ex,*mode,*opts],capture_output=True)
                assert q.returncode==0,(q.stderr,source)
                bins.append(ex)
            return bins
        for length in (1,7,8,15,16,31,32,65,257,4096):
            for op in '+^':
                for literal in (False,True):
                    source=fixture(length,op,literal)+'write64 t\nwrite64 i\nexit 0\n'
                    bins=compile_modes(source,[[],['--no-dynamic-reduce-simd'],['--sse2'],['--avx2'],['--no-vector'],['--no-opt']])
                    if '--no-opt' not in mode and not literal:assert bins[0].read_bytes()!=bins[1].read_bytes(),(length,op)
                    for start,bound in [(0,0),(0,1),(0,7),(0,8),(0,15),(0,16),(0,31),(0,32),(1,32),(3,33),(0,length),(1,length),(length-1,length),(length,length),(length+1,length),(0,length+1),(MASK,MASK),(MASK-1,MASK)]:
                        x,y,t=[rng.getrandbits(64) for _ in range(3)]
                        data=struct.pack('<5Q',bound,start,x,y,t)
                        status,expected=oracle(length,op,start,length if literal else bound,x,y,t)
                        for ex in bins:
                            q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                            assert (q.returncode,q.stdout,q.stderr)==(status,expected,b''),(length,op,literal,start,bound,q,expected)
                        checks+=1
        for body in ('while i<n\nset t=t+a[i]\nset a[i]=t\nset i=i+1\nend\n',
                     'while i<n\nset t=t+a[i]\nset n=n-1\nset i=i+1\nend\n',
                     'while i<n\nset t=t+a[i]\nset i=i+2\nend\n'):
            source='array a[16]\nlet n=input64\nlet i=0\nlet t=0\n'+body+'write64 t\nexit 0\n'
            bins=compile_modes(source,[[],['--no-dynamic-reduce-simd']])
            assert bins[0].read_bytes()==bins[1].read_bytes()
            negative+=1
        source='array a[16]\nlet n=input64\nlet i=0\nlet t=0\nwrite64 n\nwhile i<n\nset t=t^a[i]\nset i=i+1\nend\nwrite64 t\nexit 0\n'
        bins=compile_modes(source,[[],['--no-dynamic-reduce-simd'],['--no-opt']])
        for ex in bins:
            q=subprocess.run([ex],input=struct.pack('<Q',17),capture_output=True,timeout=5)
            assert (q.returncode,q.stdout,q.stderr)==(76,struct.pack('<Q',17),b'')
    print('V68_REDUCE_REPORT',checks,'differential inputs,',negative,'negative matches, trap ordering PASS')
if __name__=='__main__':main()
