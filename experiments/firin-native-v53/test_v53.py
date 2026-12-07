"""V53 affine odd recurrences: scalar oracle plus independent matrix powers."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v52'))
import test_v52
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v53.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
BASE=test_v52.BASE
SUFFIX=test_v52.SUFFIX
def matrix_mul(a,b):
    return [[sum(a[i][k]*b[k][j] for k in range(3))&MASK for j in range(3)] for i in range(3)]
def expected_large(t,i,n,m,k):
    p=[[m,1,k],[0,1,1],[0,0,1]]
    a=[[1,0,0],[0,1,0],[0,0,1]]
    count=n-i
    while count:
        if count&1:a=matrix_mul(a,p)
        p=matrix_mul(p,p);count>>=1
    return sum(a[0][j]*[t,i,1][j] for j in range(3))&MASK
def main():
    test_v52.main()
    rng=random.Random(53053)
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    bounded=huge=negative=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';src=p/'case.stc';build(compiler)
        factors=[1,3,5,7,9,17,45,81,127,2**32+1,2**63+1,MASK]+[rng.getrandbits(64)|1 for _ in range(8)]
        for m in factors:
            for expr in ('a','0',str(1<<63),'a*b'):
                src.write_text(BASE+f'while i<n\nset t=(t^({expr}))*{m}+i\nset i=i+1\nend\n'+SUFFIX)
                bins=[]
                for j,flags in enumerate((mode,mode+['--no-odd-affine'],mode+['--no-strength'],['--no-opt'])):
                    ex=p/f'case{j}';ex.unlink(missing_ok=True)
                    subprocess.run([compiler,src,'-o',ex,*flags],check=True);bins.append(ex)
                if '--no-opt' not in mode:assert bins[0].read_bytes()!=bins[1].read_bytes(),(m,expr)
                def check(start,end,key,big=False):
                    nonlocal bounded,huge
                    a=key;b=1;t=rng.getrandbits(64)
                    k=0 if expr=='0' else 1<<63 if expr==str(1<<63) else key
                    if big:
                        if '--no-opt' in mode:return
                        wanted=expected_large(t,start,end,m,k);targets=bins[:1];huge+=1
                    else:
                        wanted=t
                        for i in range(start,end):wanted=((wanted^k)*m+i)&MASK
                        targets=bins;bounded+=1
                    data=struct.pack('<5Q',end,a,b,start,t)
                    expected=struct.pack('<5Q',wanted,max(start,end),end,a,b)
                    for ex in targets:
                        q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(m,expr,start,end,k,q,expected)
                for size in (0,1,17,127,128,129,255,256,513):
                    for key in (0,1<<63,rng.getrandbits(64)|1):
                        check(MASK-size,MASK,key)
                check(17,16,0)
                for key in (0,1<<63):
                    check(0,MASK,key,True);check(17,1<<48,key,True)
        for m,expr in ((2,'a'),(6,'a'),(3,'13'),(3,'i'),(3,'t')):
            src.write_text(BASE+f'while i<n\nset t=(t^({expr}))*{m}+i\nset i=i+1\nend\n'+SUFFIX)
            bins=[]
            for j,flags in enumerate((mode,mode+['--no-odd-affine'])):
                ex=p/f'negative{j}';ex.unlink(missing_ok=True)
                subprocess.run([compiler,src,'-o',ex,*flags],check=True);bins.append(ex)
            assert bins[0].read_bytes()==bins[1].read_bytes(),(m,expr)
            negative+=1
    print('V53_ODD_REPORT',bounded,'bounded cases,',huge,'huge-count cases,',negative,'negative matches')
if __name__=='__main__':main()
