"""V38 exact rotating register recurrence, independent wrapping oracle."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v37'))
import test_v37
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v38.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def main():
    test_v37.main()
    rng=random.Random(38038)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(s,values,wanted,changed):
            nonlocal count
            expected=(0,b''.join(struct.pack('<Q',v&MASK) for v in wanted),b'')
            blobs=[]
            for mode in (flags,flags+['--no-rotate-loop'],flags+['--no-reg-direct'],['--no-opt']):
                src.write_text(s);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
                assert q.returncode==0,(s,mode,q.stderr)
                blobs.append(exe.read_bytes())
                q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v&MASK) for v in values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==expected,(s,mode,q,expected)
            if '--no-opt' not in flags:assert (blobs[0]!=blobs[1])==changed,s
            count+=1
        base='let n=input64\nlet a=input64\nlet b=input64\nlet i=input64\nlet t=input64\n'
        body='while i<n\nset t=t+a\nset t=t^b\nset a=a+b\nset b=a-b\nset i=i+1\nend\n'
        suffix='write64 t\nwrite64 a\nwrite64 b\nwrite64 i\nwrite64 n\nexit 0\n'
        for k in range(256):
            start=rng.choice([0,1,17,MASK-127,MASK-17])
            delta=rng.choice([0,1,2,3,4,5,7,8,9,15,16,31,64,127])
            end=min(MASK,start+delta)
            if k%11==0:end=max(0,start-1)
            a,b,t=[rng.getrandbits(64) for _ in range(3)]
            if k%7==0:a=b=MASK
            if k%13==0:b=0
            aa,bb,tt=a,b,t
            for _ in range(start,end):
                tt=((tt+aa)&MASK)^bb;aa,bb=(aa+bb)&MASK,aa
            check(base+body+suffix,[end,a,b,start,t],[tt,aa,bb,max(start,end),end],True)
        for n in (0,1,2,3,4,17,127):
            a,b,t=7,9,23;aa,bb,tt=a,b,t
            for _ in range(n):tt=((tt+aa)&MASK)^bb;aa=(aa+bb)&MASK;bb=(bb-aa)&MASK
            check(base+body.replace('set b=a-b','set b=b-a')+suffix,[n,a,b,0,t],[tt,aa,bb,n,n],False)
        print(f'PASS {count} additional v38 differential cases')
if __name__=='__main__':main()
