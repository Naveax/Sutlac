"""V51 recurrence contraction: independent bounded and huge-count oracles."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v49'))
import test_v49
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v51.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
BASE='let n=input64\nlet a=input64\nlet b=input64\nlet i=input64\nlet t=input64\n'
SUFFIX='write64 t\nwrite64 i\nwrite64 n\nwrite64 a\nwrite64 b\nexit 0\n'
def step(t,k,m,i):
    return ((t^k)*m+i)&MASK
def scalar(t,k,m,start,end):
    for i in range(start,end):t=step(t,k,m,i)
    return t
def main():
    test_v49.main()
    rng=random.Random(51051)
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    bounded=huge=negative=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';src=p/'case.stc';build(compiler)
        for m in (2,4,8):
            cap={2:64,4:32,8:22}[m]
            for key_expr in ('a','a*b','13','n'):
                src.write_text(BASE+f'while i<n\nset t=(t^({key_expr}))*{m}+i\nset i=i+1\nend\n'+SUFFIX)
                bins=[]
                for j,flags in enumerate((mode,mode+['--no-recurrence-window'],mode+['--no-dependency-loop'],mode+['--no-strength'],['--no-opt'])):
                    ex=p/f'case{j}';ex.unlink(missing_ok=True)
                    subprocess.run([compiler,src,'-o',ex,*flags],check=True);bins.append(ex)
                if '--no-opt' not in mode:assert bins[0].read_bytes()!=bins[1].read_bytes()
                def check(start,end,big=False):
                    nonlocal bounded,huge
                    a,b,t=[rng.getrandbits(64) for _ in range(3)]
                    key={'a':a,'a*b':a*b&MASK,'13':13,'n':end}[key_expr]
                    if big:
                        if '--no-opt' in mode:return
                        # Independently evaluate two arbitrary incoming states
                        # over a deliberately wider suffix of 64 updates.
                        wanted=scalar(MASK,key,m,end-64,end)
                        assert wanted==scalar(0,key,m,end-64,end)
                        targets=bins[:1];huge+=1
                    else:
                        wanted=scalar(t,key,m,start,end);targets=bins;bounded+=1
                    data=struct.pack('<5Q',end,a,b,start,t)
                    expected=struct.pack('<5Q',wanted,max(start,end),end,a,b)
                    for ex in targets:
                        q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(m,key_expr,start,end,q,expected)
                for size in sorted({0,1,2,3,4,7,15,21,22,23,31,32,33,63,64,65,cap-1,cap,cap+1,127,256,1024}):
                    for start in (0,17,MASK-size):check(start,start+size)
                check(17,16)
                for _ in range(12):
                    size=rng.randrange(2048);start=rng.randrange(MASK-size+1);check(start,start+size)
                for start,end in ((0,MASK),(17,1<<48),(1<<63,MASK),(MASK-(1<<32),MASK)):
                    check(start,end,True)
        # Other multipliers and a changing key cannot be shortened.
        for m,key_expr in ((0,'a'),(1,'a'),(3,'a'),(45,'a'),(8,'i')):
            src.write_text(BASE+f'while i<n\nset t=(t^({key_expr}))*{m}+i\nset i=i+1\nend\n'+SUFFIX)
            bins=[]
            for j,flags in enumerate((mode,mode+['--no-recurrence-window'])):
                ex=p/f'negative{j}';ex.unlink(missing_ok=True)
                subprocess.run([compiler,src,'-o',ex,*flags],check=True);bins.append(ex)
            assert bins[0].read_bytes()==bins[1].read_bytes(),(m,key_expr)
            a,b,t=[rng.getrandbits(64) for _ in range(3)];n=127;answer=t
            for i in range(n):answer=step(answer,i if key_expr=='i' else a,m,i)
            for ex in bins:
                q=subprocess.run([ex],input=struct.pack('<5Q',n,a,b,0,t),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(0,struct.pack('<5Q',answer,n,n,a,b),b'')
            negative+=1
    print('V51_WINDOW_REPORT',bounded,'bounded cases,',huge,'huge-count cases,',negative,'negative matches')
if __name__=='__main__':main()
