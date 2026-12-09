"""V31 paired independent arithmetic scheduling and alias fallback."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v30'))
import test_v30
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v31.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def apply(op,a,b):return {'+':a+b,'-':a-b,'*':a*b,'^':a^b}[op]&MASK
def main():
    test_v30.main()
    rng=random.Random(31031)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(s,values,wanted,changed=None,status=0,smaller=False):
            nonlocal count
            expected=(status,b''.join(struct.pack('<Q',v&MASK) for v in wanted),b'')
            blobs=[]
            for mode in (flags,flags+['--no-schedule'],['--no-opt'],flags+['--no-cse','--no-licm','--no-schedule']):
                src.write_text(s);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
                assert q.returncode==0,(s,mode,q.stderr)
                blobs.append(exe.read_bytes())
                q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v&MASK) for v in values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==expected,(s,mode,q,expected)
            if '--no-opt' not in flags:
                if changed is not None:assert (blobs[0]!=blobs[1])==changed,s
                if smaller:assert len(blobs[0])<len(blobs[1]),(s,list(map(len,blobs)))
            count+=1
        ops=['+','-','*','^']
        for k in range(256):
            a,b,d,e=[rng.getrandbits(64) for _ in range(4)]
            x,y,z=ops[k%4],ops[k//4%4],ops[k//16%4]
            out=['t','a','b','d'][k//64]
            s='let a=input64\nlet b=input64\nlet d=input64\nlet e=input64\nlet t=0\n'
            s+=f'set {out}=(a{x}b){z}(d{y}e)\nwrite64 {out}\nexit 0\n'
            check(s,[a,b,d,e],[apply(z,apply(x,a,b),apply(y,d,e))],changed=out=='t',smaller=out=='t')
        s='let n=input64\nlet a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet i=0\nlet t=0\nlet s=0\nwhile i<n\nset t=(a*b)+(c*d)\nset s=s^t\nset a=a+1\nset c=c+1\nset i=i+1\nend\nwrite64 s\nexit 0\n'
        for n in (0,1,2,17,127):
            result=0
            for i in range(n):result^=((7+i)*9+(11+i)*13)&MASK
            check(s,[n,7,9,11,13],[result],changed=True)
        check('let a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet t=0\nset t=(a*b)+(c%d)\nwrite64 t\nexit 0\n',[1,2,3,0],[],changed=False,status=75)
        check('let a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet t=0\nset t=(a*b)+(c*input64)\nwrite64 t\nexit 0\n',[1,2,3,4,5],[17],changed=False)
        check('let a=input64\nlet b=input64\nlet t=0\nset t=(a*b)+(a*b)\nwrite64 t\nexit 0\n',[7,9],[126],changed=False)
        print(f'PASS {count} additional v31 differential cases')
if __name__=='__main__':main()
