"""V49 repeated array reads: exact output, alias and bounds oracles."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v48'))
import test_v48
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v49.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def main():
    test_v48.main()
    rng=random.Random(49049)
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(s,vals,wanted,changed,status=0):
            nonlocal count
            expected=struct.pack('<'+'Q'*len(wanted),*wanted);blobs=[]
            for flags in (mode,mode+['--no-array-reuse'],mode+['--no-mem-opt'],mode+['--no-reg-direct'],['--no-opt']):
                src.write_text(s);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*flags],capture_output=True,timeout=5)
                assert q.returncode==0,(s,flags,q.stderr)
                blobs.append(exe.read_bytes())
                q=subprocess.run([exe],input=struct.pack('<'+'Q'*len(vals),*vals),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(status,expected,b''),(s,flags,q,expected)
            if '--no-opt' not in mode:assert (blobs[0]!=blobs[1])==changed,s
            count+=1
        def eval_ops(value,ops,cell):
            for op in ops:value={'+':value+cell,'-':value-cell,'*':value*cell,'^':value^cell}[op]&MASK
            return value
        for j in range(384):
            length=rng.choice([1,4,17,128]);idx=rng.randrange(length);cell=rng.getrandbits(64);value=rng.getrandbits(64)
            size=rng.choice([1,2,3,4,7,8,9]);ops=[rng.choice('+-*^') for _ in range(size)]
            alias=j%3==0;literal=j%3==1
            state='i' if alias else 't';index=str(idx) if literal else 'i'
            base=f'array a[{length}]\nlet i=input64\nlet t=input64\nlet v=input64\nset a[i]=v\n'
            expr=state
            for op in ops:expr=f'({expr}{op}a[{index}])'
            result=eval_ops(idx if alias else value,ops,cell)
            check(base+f'set {state}={expr}\nwrite64 i\nwrite64 t\nwrite64 v\nexit 0\n',[idx,value,cell],[result if alias else idx,value if alias else result,cell],2<=size<=8)
        for idx in (4,5,MASK):
            s='array a[4]\nlet i=input64\nlet t=input64\nset t=(t+a[i])^a[i]\nwrite64 t\nexit 0\n'
            check(s,[idx,9],[],True,76)
        # Different indices/arrays or a non-self destination cannot match.
        for j in range(32):
            idx=j%4;value=rng.getrandbits(64);cell=rng.getrandbits(64)
            base='array a[4]\narray b[4]\nlet i=input64\nlet t=input64\nlet v=input64\nlet out=0\nset a[i]=v\nset b[i]=v+1\n'
            expr='(t+a[i])^b[i]' if j%2==0 else '(t+a[i])^a[i]'
            state='t' if j%2==0 else 'out'
            result=((value+cell)&MASK)^(((cell+1)&MASK) if j%2==0 else cell)
            check(base+f'set {state}={expr}\nwrite64 {state}\nexit 0\n',[idx,value,cell],[result],False)
        for n in (0,1,2,7,17,127):
            s='array a[17]\nlet n=input64\nlet i=0\nlet t=input64\nlet v=input64\nset a[0]=v\nwhile i<n\nset t=((t+a[0])^a[0])*a[0]\nset i=i+1\nend\nwrite64 t\nwrite64 i\nexit 0\n'
            t=rng.getrandbits(64);v=rng.getrandbits(64);answer=t
            for _ in range(n):answer=eval_ops(answer,'+^*',v)
            check(s,[n,t,v],[answer,n],True)
    print(f'PASS {count} additional v49 differential cases; bounds exit 76 preserved')
if __name__=='__main__':main()
