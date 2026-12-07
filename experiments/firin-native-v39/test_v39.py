"""V39 repeated product induction: independent oracle and observable locals."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v38'))
import test_v38
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v39.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def main():
    test_v38.main()
    rng=random.Random(39039)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(s,values,wanted,changed):
            nonlocal count
            expected=(0,b''.join(struct.pack('<Q',v&MASK) for v in wanted),b'')
            blobs=[]
            for mode in (flags,flags+['--no-repeated-loop'],flags+['--no-cse'],['--no-opt']):
                src.write_text(s);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
                assert q.returncode==0,(s,mode,q.stderr)
                blobs.append(exe.read_bytes())
                q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v&MASK) for v in values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==expected,(s,mode,q,expected)
            if '--no-opt' not in flags:assert (blobs[0]!=blobs[1])==changed,s
            count+=1
        base='let n=input64\nlet a=input64\nlet b=input64\nlet i=input64\nlet t=input64\n'
        body='while i<n\nset t=(a*b)+((a*b)^t)\nset a=a+1\nset i=i+1\nend\n'
        suffix='write64 t\nwrite64 a\nwrite64 b\nwrite64 i\nwrite64 n\nexit 0\n'
        for k in range(288):
            start=rng.choice([0,1,17,MASK-127,MASK-17])
            delta=rng.choice([0,1,2,3,4,5,7,8,9,15,16,31,64,127])
            end=min(MASK,start+delta)
            if k%11==0:end=max(0,start-1)
            a,b,t=[rng.getrandbits(64) for _ in range(3)]
            if k%7==0:a=b=MASK
            if k%13==0:b=0
            if k%17==0:b=1
            aa,tt=a,t
            for _ in range(start,end):
                v=(aa*b)&MASK;tt=(v+(v^tt))&MASK;aa=(aa+1)&MASK
            actual=body if k%2 else body.replace('((a*b)^t)','((b*a)^t)')
            check(base+actual+suffix,[end,a,b,start,t],[tt,aa,b,max(start,end),end],True)
        for n in (0,1,2,3,4,17,127):
            a,b,t=7,9,23;aa,tt=a,t
            for _ in range(n):
                v=aa*b&MASK;tt=(v+(v^tt))&MASK;aa=(aa+2)&MASK
            check(base+body.replace('set a=a+1','set a=a+2')+suffix,[n,a,b,0,t],[tt,aa,b,n,n],False)
        for n in (0,1,2,17):
            a,b,t=7,9,23;aa,tt=a,t
            for _ in range(n):
                v=aa*b&MASK;tt=(v-(v^tt))&MASK;aa=(aa+1)&MASK
            check(base+body.replace(')+(',')-(')+suffix,[n,a,b,0,t],[tt,aa,b,n,n],False)
        print(f'PASS {count} additional v39 differential cases')
if __name__=='__main__':main()
