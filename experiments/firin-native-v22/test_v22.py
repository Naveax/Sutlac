"""V22 bounded compile-time calls, nested calls, branches, loops and fallback."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v21'))
import test_v21
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v22.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def main():
    test_v21.main()
    rng=random.Random(22022)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(s,values,wanted,status=0,changed=False):
            nonlocal count
            expected=(status,b''.join(struct.pack('<Q',v&MASK) for v in wanted),b'')
            blobs=[]
            for mode in (flags,flags+['--no-const-call'],['--no-opt']):
                src.write_text(s);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
                assert q.returncode==0,(s,mode,q.stderr)
                blobs.append(exe.read_bytes())
                q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v&MASK) for v in values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==expected,(s,mode,q,expected)
            if changed and '--no-opt' not in flags:assert blobs[0]!=blobs[1],s
            count+=1
        for j in range(160):
            a,b,x=(rng.getrandbits(64) for _ in range(3));m=rng.randrange(1,1<<32)
            s=f'fn f(a,b)\nreturn (a*7+b)%{m}\nend\nfn g(a,b)\nreturn f(a,b)*3+5\nend\nlet x=input64\nwrite64 x+g({a},{b})\nexit 0\n'
            check(s,[x],[x+(((a*7+b)&MASK)%m)*3+5],changed=True)
        for j in range(96):
            n=rng.randrange(40);x=rng.getrandbits(64)
            s=f'fn f(n)\nlet i=0\nlet t=3\nwhile i<n\nif i<7\nset t=t*3+i\nelse\nset t=t^i\nend\nset i=i+1\nend\nreturn t\nend\nlet x=input64\nwrite64 x+f({n})\nexit 0\n'
            t=3
            for i in range(n):t=((t*3+i) if i<7 else (t^i))&MASK
            check(s,[x],[x+t],changed=True)
        for width in (8,16,32):
            mask=(1<<width)-1
            for j in range(16):
                a,b=(rng.getrandbits(64) for _ in range(2))
                s=f'fn f(a:u{width},b:u{width})->u{width}\nreturn (a*b)%u{width}(17)\nend\nwrite64 u64(f(u{width}({a}),u{width}({b})))\nexit 0\n'
                check(s,[],[((a*b)&mask)%17],changed=True)
        check('fn f()\nreturn 7%3\nend\nwrite64 f()\nexit 0\n',[],[1],changed=True)
        check('fn f(a)\nreturn a%0\nend\nwrite64 f(5)\nexit 0\n',[],[],75)
        check('fn f(a)\nreturn a%7\nend\nwrite64 f(input64)\nwrite64 input64\nexit 0\n',[12,9],[5,9])
        check('fn f(a,b)\nreturn a%7\nend\nwrite64 f(12,input64)\nwrite64 input64\nexit 0\n',[8,9],[5,9])
        check('fn f(n)\nlet i=0\nwhile i<n\nset i=i+1\nend\nreturn i\nend\nwrite64 f(5000)\nexit 0\n',[],[5000])
        check('fn f()\nwhile true\nend\nreturn 3\nend\nlet x=input64\nif x<1\nwrite64 f()\nend\nwrite64 9\nexit 0\n',[1],[9])
        check('fn f(a:bool)->bool\nif a\nreturn false\nend\nreturn true\nend\nlet t=0\nif f(false)\nset t=7\nend\nwrite64 t\nexit 0\n',[],[7])
        check('fn f(a)\nreturn a%0\nend\nlet x=input64\nif x<1\nwrite64 f(5)\nend\nwrite64 9\nexit 0\n',[1],[9])
        print(f'PASS {count} additional v22 differential cases')
if __name__=='__main__':main()
