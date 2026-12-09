"""V30 statement-local CSE: repeated expressions, mutations, branches and effects."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v29'))
import test_v29
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v30.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def main():
    test_v29.main()
    rng=random.Random(30030)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(s,values,wanted,changed=None,status=0):
            nonlocal count
            expected=(status,b''.join(struct.pack('<Q',v&MASK) for v in wanted),b'')
            blobs=[]
            for mode in (flags,flags+['--no-cse'],['--no-opt'],flags+['--no-licm','--no-cse']):
                src.write_text(s);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
                assert q.returncode==0,(s,mode,q.stderr)
                blobs.append(exe.read_bytes())
                q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v&MASK) for v in values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==expected,(s,mode,q,expected)
            if changed is not None and '--no-opt' not in flags:assert (blobs[0]!=blobs[1])==changed,s
            count+=1
        for k in range(192):
            n=rng.randrange(25);a=rng.getrandbits(64);b=rng.getrandbits(64);t=0
            op=['+','-','*','^'][k%4];reverse=k%3==0
            rhs=f'b{op}a' if reverse else f'a{op}b'
            s='let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\n'
            s+=f'set t=(a{op}b)+(({rhs})^t)\nset a=a+1\nset i=i+1\nend\nwrite64 t\nexit 0\n'
            def f(x,y):return {'+':x+y,'-':x-y,'*':x*y,'^':x^y}[op]&MASK
            aa=a
            for _ in range(n):
                t=(f(aa,b)+((f(b,aa) if reverse else f(aa,b))^t))&MASK
                aa=(aa+1)&MASK
            check(s,[n,a,b],[t],changed=not (op=='-' and reverse))
        for n in (0,1,2,17):
            s='let n=input64\nlet a=input64\nlet b=input64\nlet i=0\nlet t=0\nwhile i<n\nif i<2\nset t=(a*b)+((a*b)^t)\nelse\nset t=(a+b)+((b+a)^t)\nend\nset a=a+1\nset i=i+1\nend\nwrite64 t\nexit 0\n'
            v=0
            for i in range(n):
                x=(7+i)*9 if i<2 else 7+i+9
                v=(x+(x^v))&MASK
            check(s,[n,7,9],[v])
        check('let a=input64\nlet b=input64\nwrite64 (a*b)+(a*b)\nset a=a+1\nwrite64 (a*b)+(a*b)\nexit 0\n',[7,9],[126,144],changed=True)
        check('let a=input64\nlet b=input64\nwrite64 (a*b)+((a*b)^input64)\nexit 0\n',[7,9,5],[63+(63^5)],changed=False)
        check('let a=input64\nlet b=input64\nwrite64 (a*b)+(a*b)+(a%0)\nexit 0\n',[7,9],[],changed=False,status=75)
        check('let a=input64\nlet b=input64\nwrite64 (a-b)+(b-a)\nexit 0\n',[7,9],[0],changed=False)
        check('let a=input64\nlet b=input64\nwrite64 (a*b)+(a*b)\nexit 0\n',[MASK,9],[MASK*18],changed=True)
        print(f'PASS {count} additional v30 differential cases')
if __name__=='__main__':main()
