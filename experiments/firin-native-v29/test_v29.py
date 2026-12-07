"""V29: invariant runtime arithmetic, mutable fallback, zero-trip, traps."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v28'))
import test_v28
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v29.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def main():
    test_v28.main()
    rng=random.Random(29029)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(s,values,wanted,changed=None,status=0):
            nonlocal count
            expected=(status,b''.join(struct.pack('<Q',v&MASK) for v in wanted),b'')
            blobs=[]
            for mode in (flags,flags+['--no-licm'],['--no-opt']):
                src.write_text(s);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
                assert q.returncode==0,(s,mode,q.stderr)
                blobs.append(exe.read_bytes())
                q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v&MASK) for v in values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==expected,(s,mode,q,expected)
            if changed is not None and '--no-opt' not in flags:assert (blobs[0]!=blobs[1])==changed,s
            count+=1
        for k in range(160):
            n=rng.randrange(40);a=rng.getrandbits(64);b=rng.getrandbits(64);t=0
            op=['+','-','*','^'][k%4]
            mutable=k%5==0
            s='let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\n'
            s+=f'set t=(t^(a{op}b))*3+i\n'
            if mutable:s+='set a=a+1\n'
            s+='set i=i+1\nend\nwrite64 t\nexit 0\n'
            aa=a
            for i in range(n):
                v={'+':aa+b,'-':aa-b,'*':aa*b,'^':aa^b}[op]&MASK
                t=((t^v)*3+i)&MASK
                if mutable:aa=(aa+1)&MASK
            check(s,[n,a,b],[t],changed=not mutable)
        for n in (0,1,2,17):
            s='let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nif i<2\nset t=t+(a*b)\nelse\nset t=t^(a*b)\nend\nset i=i+1\nend\nwrite64 t\nexit 0\n'
            v=0
            for i in range(n):v=((v+63) if i<2 else (v^63))&MASK
            check(s,[n,7,9],[v])
        # No speculative modulo/array/call operations, and no read hoisting.
        check('let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=t+(a%b)\nset i=i+1\nend\nwrite64 t\nexit 0\n',[0,7,0],[0],changed=False)
        check('let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=t+(a%b)\nset i=i+1\nend\nwrite64 t\nexit 0\n',[1,7,0],[],changed=False,status=75)
        check('let n=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=t+input64\nset i=i+1\nend\nwrite64 t\nexit 0\n',[2,7,9],[16],changed=False)
        print(f'PASS {count} additional v29 differential cases')
if __name__=='__main__':main()
