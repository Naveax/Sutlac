"""V71 finite state arithmetic: independent map squaring oracle and native parity."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v69'))
import test_v69
import test_inherited
MASK=(1<<64)-1
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v71.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
BASE='let n=input64\nlet i=input64\nlet t=input64\n'
SUFFIX='write64 t\nwrite64 i\nwrite64 n\nexit 0\n'
def source(op,k,m):
    return BASE+f'while i<n\nset t=(t{op}{k})%{m}\nset i=i+1\nend\n'+SUFFIX
def step(t,op,k,m):
    return ({'+':lambda:t+k,'-':lambda:t-k,'*':lambda:t*k,'^':lambda:t^k}[op]()&MASK)%m
def oracle(t,op,k,m,count):
    if not count:return t
    t=step(t,op,k,m);count-=1
    mapping=[step(i,op,k,m) for i in range(m)]
    while count:
        if count&1:t=mapping[t]
        mapping=[mapping[x] for x in mapping];count>>=1
    return t
def main():
    rng=random.Random(71071);bounded=huge=negative=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        def compile_modes(s,variants):
            src.write_text(s);out=[]
            for j,flags in enumerate(variants):
                ex=p/f'case{j}';ex.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',ex,*flags],capture_output=True)
                assert q.returncode==0,(q.stderr,s)
                out.append(ex)
            return out
        for op in '+-*^':
            for k in range(11):
                for m in range(1,11):
                    bins=compile_modes(source(op,k,m),[[],['--small-state'],['--no-opt']])
                    assert bins[0].read_bytes()!=bins[1].read_bytes(),(op,k,m)
                    for start,n,t in [(0,0,MASK),(1,0,17),(0,1,MASK),(0,2,1<<63),(0,7,0),(3,13,1),(0,32,MASK-3),(MASK-31,MASK,rng.getrandbits(64)),(0,127,rng.getrandbits(64)),(0,513,rng.getrandbits(64))]:
                        count=max(n-start,0);expected=oracle(t,op,k,m,count);scalar=t
                        for _ in range(count):scalar=step(scalar,op,k,m)
                        assert scalar==expected
                        data=struct.pack('<3Q',n,start,t);wanted=struct.pack('<3Q',expected,max(start,n),n)
                        for ex in bins:
                            q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                            assert (q.returncode,q.stdout,q.stderr)==(0,wanted,b''),(op,k,m,start,n,t,q,wanted)
                        bounded+=1
                    for start,n in ((0,MASK),(1,1<<63),(MASK-1048576,MASK)):
                        t=rng.getrandbits(64);wanted=struct.pack('<3Q',oracle(t,op,k,m,n-start),n,n)
                        q=subprocess.run([bins[1]],input=struct.pack('<3Q',n,start,t),capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(0,wanted,b''),(op,k,m,start,n,q,wanted)
                        huge+=1
        for body in ('while i<n\nset t=(t*11)%7\nset i=i+1\nend\n',
                     'while i<n\nset t=(t*7)%11\nset i=i+1\nend\n',
                     'while i<n\nset t=(t*7)%0\nset i=i+1\nend\n',
                     'while i<n\nset t=(t*i)%7\nset i=i+1\nend\n',
                     'while i<n\nset t=(t*7)%7\nwrite64 t\nset i=i+1\nend\n',
                     'while i<n\nset t=(t*7)%7\nset i=i+2\nend\n'):
            bins=compile_modes(BASE+body+SUFFIX,[[],['--small-state']])
            assert bins[0].read_bytes()==bins[1].read_bytes(),body
            negative+=1
        for flag in ('--no-opt','--no-strength','--no-reg-direct'):
            bins=compile_modes(source('*',7,9),[[flag],[flag,'--small-state']])
            assert bins[0].read_bytes()==bins[1].read_bytes(),flag
        bins=compile_modes(source('*',7,0),[[],['--small-state'],['--no-opt']])
        for ex in bins:
            q=subprocess.run([ex],input=struct.pack('<3Q',1,0,5),capture_output=True)
            assert (q.returncode,q.stdout,q.stderr)==(75,b'',b'')
    print('V71_SMALL_STATE_REPORT',bounded,'bounded cases,',huge,'huge cases,',negative,'negative matches PASS')
if __name__=='__main__':main()
