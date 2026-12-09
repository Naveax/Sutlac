"""V67 exact invariant cell reduction and zero-trip/trap oracle."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v66'))
import test_v66
import test_inherited
MASK=test_inherited.MASK
BASE='array a[16]\nlet n=input64\nlet k=input64\nlet v=input64\nlet i=input64\nlet t=input64\nset a[0]=v\n'
SUFFIX='write64 t\nwrite64 i\nwrite64 n\nwrite64 k\nwrite64 v\nwrite64 a[0]\nexit 0\n'
def oracle(t,v,op,count):
    if op=='+':return (t+v*count)&MASK
    if op=='-':return (t-v*count)&MASK
    if op=='^':return t^(v if count&1 else 0)
    return t*pow(v,count,1<<64)&MASK
def main():
    test_v66.main()
    rng=random.Random(67067)
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    bounded=huge=negative=0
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
        for op in '+-^*':
            for ix in ('0','k','n'):
                body=f'while i<n\nset t=t{op}a[{ix}]\nset i=i+1\nend\n'
                bins=compile_modes(BASE+body+SUFFIX,[[],['--no-invariant-cell'],['--no-licm'],['--no-opt']])
                if '--no-opt' not in mode:assert bins[0].read_bytes()!=bins[1].read_bytes(),(op,ix)
                for count in (0,1,2,3,7,63,64,127,128,513):
                    for k in (0,1,15,16,MASK):
                        start=0;n=count;t=rng.getrandbits(64);v=rng.getrandbits(64)
                        index={'0':0,'k':k,'n':n}[ix]
                        status=76 if count and index>=16 else 0
                        val=v if index==0 else 0
                        scalar=t
                        for _ in range(count):
                            scalar={'+':lambda:scalar+val,'-':lambda:scalar-val,'^':lambda:scalar^val,'*':lambda:scalar*val}[op]()&MASK
                        assert scalar==oracle(t,val,op,count)
                        expected=b'' if status else struct.pack('<6Q',scalar,n,n,k,v,v)
                        data=struct.pack('<5Q',n,k,v,start,t)
                        for ex in bins:
                            q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                            assert (q.returncode,q.stdout,q.stderr)==(status,expected,b''),(op,ix,q,expected)
                        bounded+=1
                for start,n in ((17,16),(MASK-257,MASK),(0,MASK),(1,1<<63)):
                    if '--no-opt' in mode and n-start>1024:continue
                    for v in (0,1,2,MASK,0x9e3779b97f4a7c15):
                        k=0;t=rng.getrandbits(64);count=max(0,n-start)
                        index={'0':0,'k':k,'n':n}[ix];status=76 if count and index>=16 else 0
                        expected=b'' if status else struct.pack('<6Q',oracle(t,v if index==0 else 0,op,count),max(start,n),n,k,v,v)
                        q=subprocess.run([bins[0]],input=struct.pack('<5Q',n,k,v,start,t),capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(status,expected,b''),(op,ix,start,n,q)
                        huge+=1
        for body in ('while i<n\nset t=t+a[i]\nset i=i+1\nend\n',
                     'while i<n\nset t=t+a[t]\nset i=i+1\nend\n',
                     'while i<n\nset t=t+a[k]\nset a[k]=t\nset i=i+1\nend\n',
                     'while i<n\nset t=t+a[k]\nset k=k+1\nset i=i+1\nend\n',
                     'while i<n\nset t=t+a[16]\nset i=i+1\nend\n'):
            bins=compile_modes(BASE+body+SUFFIX,[[],['--no-invariant-cell']])
            assert bins[0].read_bytes()==bins[1].read_bytes(),body
            negative+=1
    print('V67_CELL_REPORT',bounded,'bounded cases,',huge,'edge/huge cases,',negative,'negative matches')
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v67.c'),'-o',str(path)],check=True)

for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
if __name__=='__main__':main()
