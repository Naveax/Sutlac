"""V21 constant expressions, immutable locals, partial trees and traps."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v20'))
import test_v20
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v21.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def main():
    test_v20.main()
    rng=random.Random(21021)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(s,values,wanted,status=0,smaller=False):
            nonlocal count
            expected=(status,b''.join(struct.pack('<Q',v&MASK) for v in wanted),b'')
            blobs=[]
            for mode in (flags,flags+['--no-const-fold'],['--no-opt']):
                src.write_text(s);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
                assert q.returncode==0,(s,mode,q.stderr)
                blobs.append(exe.read_bytes())
                q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v&MASK) for v in values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==expected,(s,mode,q,expected)
            if smaller and '--no-opt' not in flags:assert len(blobs[0])<len(blobs[1]),(len(blobs[0]),len(blobs[1]),s)
            count+=1
        for k in range(192):
            a,b,z=(rng.getrandbits(64) for _ in range(3));m=rng.randrange(1,1<<32)
            v=((a*b+z)&MASK)%m
            s=f'let a={a}\nlet b={b}\nlet c=(a*b+{z})%{m}\nlet x=input64\nwrite64 x^((a*b+{z})%{m})\nwrite64 c\nexit 0\n'
            check(s,[z],[z^v,v])
        for width in (8,16,32):
            mask=(1<<width)-1
            for _ in range(32):
                a,b,z=(rng.getrandbits(64) for _ in range(3))
                s=f'let a:u{width}=u{width}({a})\nlet b:u{width}=u{width}({b})\nlet c:u{width}=a*b+u{width}({z})\nwrite64 u64(c)\nexit 0\n'
                check(s,[],[(a*b+z)&mask])
        check('let a=7\nlet b=9\nlet x=input64\nwrite64 x+((a*b+3)*(a+b+17))\nexit 0\n',[4],[4+66*33],smaller=True)
        check('let a=7\nlet x=input64\nif x<1\nset a=8\nend\nwrite64 a*9\nexit 0\n',[0],[72])
        check('let a=7\nlet x=input64\nif x<1\nset a=8\nend\nwrite64 a*9\nexit 0\n',[1],[63])
        check('let a=7\nlet i=0\nwhile i<5\nset a=a+1\nset i=i+1\nend\nwrite64 a*9\nexit 0\n',[],[108])
        check('let a=7\nwrite64 (a*3)%0\nexit 0\n',[],[],75)
        check('array a[1]\nwrite64 a[2*3]+4\nexit 0\n',[],[],76)
        check('let a=7\nwrite64 input64+(a*3)\nwrite64 input64\nexit 0\n',[5,9],[26,9])
        check('fn f(x)\nlet a=7\nreturn x+(a*3)\nend\nwrite64 f(input64)\nexit 0\n',[5],[26])
        check('fn f(x)\nlet a=7\nreturn x%0+a*3\nend\nwrite64 f(input64)\nexit 0\n',[5],[],75)
        check('let a:bool=true\nlet b:bool=false\nlet t=0\nif a!=b\nset t=9\nend\nwrite64 t\nexit 0\n',[],[9])
        print(f'PASS {count} additional v21 differential cases')
if __name__=='__main__':main()
