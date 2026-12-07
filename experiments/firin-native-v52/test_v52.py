"""V52 even multiplier contraction, full u64 coefficient coverage."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v51'))
import test_v51
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v52.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
BASE=test_v51.BASE
SUFFIX=test_v51.SUFFIX
def scalar(t,k,m,start,end):
    for i in range(start,end):t=((t^k)*m+i)&MASK
    return t
def main():
    test_v51.main()
    rng=random.Random(52052)
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    bounded=huge=negative=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';src=p/'case.stc';build(compiler)
        factors={6,10,12,16,24,256,65536,1<<32,1<<63,MASK-1,MASK-3,MASK-127}
        for shift in range(1,64):
            factors.add(((rng.getrandbits(64)|1)<<shift)&MASK)
        factors-= {0,1,2,4,8}
        assert {(m&-m).bit_length()-1 for m in factors}==set(range(1,64))
        for j,m in enumerate(sorted(factors)):
            shift=(m&-m).bit_length()-1;cap=(64+shift-1)//shift
            key_expr=('a','a*b','13','n')[j%4]
            src.write_text(BASE+f'while i<n\nset t=(t^({key_expr}))*{m}+i\nset i=i+1\nend\n'+SUFFIX)
            bins=[]
            for i,flags in enumerate((mode,mode+['--no-recurrence-even'],mode+['--no-dependency-loop'],mode+['--no-strength'],['--no-opt'])):
                ex=p/f'case{i}';ex.unlink(missing_ok=True)
                subprocess.run([compiler,src,'-o',ex,*flags],check=True);bins.append(ex)
            if '--no-opt' not in mode:
                assert bins[0].read_bytes()!=bins[1].read_bytes(),(m,key_expr)
                assert bins[0].read_bytes()==bins[2].read_bytes(),(m,key_expr)
            def check(start,end,big=False):
                nonlocal bounded,huge
                a,b,t=[rng.getrandbits(64) for _ in range(3)]
                key={'a':a,'a*b':a*b&MASK,'13':13,'n':end}[key_expr]
                if big:
                    if '--no-opt' in mode:return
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
            for size in sorted({0,1,2,max(0,cap-1),cap,cap+1,64,127,257}):
                check(0,size);check(MASK-size,MASK)
            check(17,16)
            check(0,MASK,True);check(17,1<<48,True)
        for m,key_expr in ((0,'a'),(1,'a'),(2,'a'),(4,'a'),(8,'a'),(3,'a'),(45,'a'),(MASK,'a'),(6,'i'),(6,'t')):
            src.write_text(BASE+f'while i<n\nset t=(t^({key_expr}))*{m}+i\nset i=i+1\nend\n'+SUFFIX)
            bins=[]
            for j,flags in enumerate((mode,mode+['--no-recurrence-even'])):
                ex=p/f'negative{j}';ex.unlink(missing_ok=True)
                subprocess.run([compiler,src,'-o',ex,*flags],check=True);bins.append(ex)
            assert bins[0].read_bytes()==bins[1].read_bytes(),(m,key_expr)
            a,b,t=[rng.getrandbits(64) for _ in range(3)];answer=t;n=127
            for i in range(n):
                key=i if key_expr=='i' else answer if key_expr=='t' else a
                answer=((answer^key)*m+i)&MASK
            for ex in bins:
                q=subprocess.run([ex],input=struct.pack('<5Q',n,a,b,0,t),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(0,struct.pack('<5Q',answer,n,n,a,b),b'')
            negative+=1
    print('V52_EVEN_REPORT',len(factors),'multipliers,',bounded,'bounded cases,',huge,'huge-count cases,',negative,'negative matches')
if __name__=='__main__':main()
