"""V45 recurrence dependencies, independent wrapping oracle."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v44'))
import test_v44
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v45.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def main():
    test_v44.main()
    rng=random.Random(45045)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(source,values,wanted,changed):
            nonlocal count
            expected=(0,struct.pack('<QQQ',*wanted),b'')
            blobs=[]
            for mode in (flags,flags+['--no-dependency-loop'],flags+['--no-strength'],['--no-opt']):
                src.write_text(source);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
                assert q.returncode==0,(source,mode,q.stderr)
                blobs.append(exe.read_bytes())
                q=subprocess.run([exe],input=struct.pack('<'+'Q'*len(values),*values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==expected,(source,mode,q,expected)
            if '--no-opt' not in flags:assert (blobs[0]!=blobs[1])==changed,source
            count+=1
        suffix='write64 t\nwrite64 i\nwrite64 n\nexit 0\n'
        for j in range(384):
            start=rng.choice([0,1,17,MASK-127,MASK-17]);end=min(MASK,start+rng.choice([0,1,2,3,4,5,7,8,9,15,16,31,64,127]))
            if j%11==0:end=max(0,start-1)
            a,b,t=[rng.getrandbits(64) for _ in range(3)]
            m=rng.choice([0,1,2,3,4,5,8,9,17,45,81,127,65536,1<<32,1<<63,MASK,0xffffffffffffff80])
            base='let n=input64\nlet a=input64\nlet b=input64\nlet i=input64\nlet t=input64\n'
            expr,key=[('a',a),('a*b',a*b&MASK),('13',13),('((13*19+17)*(13+19+11))',(13*19+17)*(13+19+11))][j%4]
            body=f'while i<n\nset t=(t^({expr}))*{m}+i\nset i=i+1\nend\n'
            tt=t
            for i in range(start,end):tt=((tt^key)*m+i)&MASK
            check(base+body+suffix,[end,a,b,start,t],[tt,max(start,end),end],m in (0,1,2,4,8))
        for j in range(16):
            n=j;a=13;b=19;t=7
            base='let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=input64\n'
            body='while i<n\nset t=(t^i)*3+i\nset i=i+1\nend\n'
            tt=t
            for i in range(n):tt=((tt^i)*3+i)&MASK
            check(base+body+suffix,[n,a,b,t],[tt,n,n],False)
        print(f'PASS {count} additional v45 differential cases')
if __name__=='__main__':main()
