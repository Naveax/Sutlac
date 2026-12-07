"""V54 general XOR progression: exact recursive integer floor-sum oracle."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v53'))
import test_v53
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v54.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
BASE='let n=input64\nlet a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet i=input64\nlet t=input64\nlet s=input64\n'
BODY='while i<n\nset t=(a*b)+(c*d)\nset s=s^t\nset a=a+1\nset c=c+1\nset i=i+1\nend\n'
SUFFIX='write64 t\nwrite64 s\nwrite64 a\nwrite64 b\nwrite64 c\nwrite64 d\nwrite64 i\nwrite64 n\nexit 0\n'
def floors(n,m,a,b):
    qa,a=divmod(a,m);qb,b=divmod(b,m)
    s=qa*n*(n-1)//2+qb*n
    if a==0 or n==0:return s
    # Transpose using last lattice row, not the emitter's y=a*n+b.
    h=(a*(n-1)+b)//m
    if h==0:return s
    return s+n*h-floors(h,a,m,m+a-1-b)
def xor_sum(n,a,d):
    return sum((floors(n,1<<j,d,a)&1)<<j for j in range(64))
def main():
    test_v53.main()
    rng=random.Random(54054)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    bounded=huge=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';src=p/'case.stc';build(compiler);src.write_text(BASE+BODY+SUFFIX)
        bins=[]
        for i,mode in enumerate((flags,flags+['--no-pair-floor'],flags+['--no-pair-closed'],flags+['--no-pair-simd'],['--no-opt'])):
            exe=p/f'case{i}';subprocess.run([compiler,src,'-o',exe,*mode],check=True);bins.append(exe)
        if '--no-opt' not in flags:assert bins[0].read_bytes()!=bins[1].read_bytes()
        def check(start,count,stride,big=False):
            nonlocal bounded,huge
            a,b,c,t,s=[rng.getrandbits(64) for _ in range(5)];d=(stride-b)&MASK;end=start+count
            first=(a*b+c*d)&MASK
            result=xor_sum(count,first,stride)
            if not big:
                scalar=0
                for j in range(count):scalar^=(first+j*stride)&MASK
                assert result==scalar
                targets=bins;bounded+=1
            else:
                if '--no-opt' in flags:return
                targets=[bins[0],bins[2],bins[3]];huge+=1
            wanted=((first+(count-1)*stride)&MASK if count else t,s^result,(a+count)&MASK,b,(c+count)&MASK,d,end,end)
            data=struct.pack('<8Q',end,a,b,c,d,start,t,s)
            for exe in targets:
                q=subprocess.run([exe],input=data,capture_output=True,timeout=10)
                assert (q.returncode,q.stdout,q.stderr)==(0,struct.pack('<8Q',*wanted),b''),(start,count,stride,exe,q,wanted)
        for j in range(96):check(0,rng.randrange(257),rng.getrandbits(64))
        for count in (1048575,1048576,1048577):
            for stride in (0,22,MASK-2,0x9e3779b97f4a7c15):
                check(MASK-count,count,stride)
        for j in range(128):
            stride=rng.choice([0,1,1<<63,MASK,rng.getrandbits(64)])
            count=rng.choice([1<<40,MASK, (1<<63)+17, rng.randrange(1<<32,MASK)])
            check(MASK-count,count,stride,True)
    print('V54_FLOOR_REPORT',bounded,'bounded cases,',huge,'huge-count cases')
if __name__=='__main__':main()
