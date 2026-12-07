"""Register selection: alias combinations, deep spills and observable fallback."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v22'))
import test_v22
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v23.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def main():
    test_v22.main()
    rng=random.Random(23023)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(s,values,wanted,smaller=False):
            nonlocal count
            expected=(0,b''.join(struct.pack('<Q',v&MASK) for v in wanted),b'')
            sizes=[]
            for mode in (flags,flags+['--no-reg-direct'],['--no-opt']):
                src.write_text(s);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
                assert q.returncode==0,(s,mode,q.stderr)
                sizes.append(exe.stat().st_size)
                q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v&MASK) for v in values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==expected,(s,mode,q,expected)
            if smaller and '--no-opt' not in flags:assert sizes[0]<sizes[1],(s,sizes)
            count+=1
        names=['a','b','c','d']
        for k in range(192):
            vals=[rng.getrandbits(64) for _ in names];original=vals[:]
            lhs=k%4;rhs=(k//4)%4;dst=(k//16)%4;op=['+','-','*','^'][(k//48)%4]
            x,y=vals[lhs],vals[rhs]
            vals[dst]={'+':x+y,'-':x-y,'*':x*y,'^':x^y}[op]&MASK
            s=''.join(f'let {name}=input64\n' for name in names)
            s+=f'set {names[dst]}={names[lhs]}{op}{names[rhs]}\n'
            s+=''.join(f'write64 {name}\n' for name in names)+'exit 0\n'
            check(s,original,vals,smaller=dst==lhs and lhs!=rhs)
        for k in range(48):
            vals=[rng.getrandbits(64) for _ in names];depth=6+k%15
            exp='a+b';expected=(vals[0]+vals[1])&MASK
            for j in range(depth):
                idx=j%4;op=['+','-','*','^'][j%4];x=vals[idx]
                exp=f'{names[idx]}{op}({exp})'
                expected={'+':x+expected,'-':x-expected,'*':x*expected,'^':x^expected}[op]&MASK
            s=''.join(f'let {name}=input64\n' for name in names)+f'write64 {exp}\nexit 0\n'
            check(s,vals,[expected])
        check('let a=input64\nlet b=input64\nlet t=0\nset t=a+b\nwrite64 t\nexit 0\n',[7,9],[16],smaller=True)
        check('let a=input64\nlet b=input64\nset a=b-a\nwrite64 a\nwrite64 b\nexit 0\n',[7,9],[2,9])
        check('fn f(a,b)\nlet c=0\nset c=a+b\nreturn c\nend\nlet a=input64\nlet b=input64\nwrite64 f(a,b)\nexit 0\n',[7,9],[16])
        check('let a:u8=u8(input64)\nlet b:u8=u8(input64)\nset a=a+b\nwrite64 u64(a)\nexit 0\n',[255,2],[1])
        # A callee's declaration boundary must not inherit main's prefix.
        s='fn f(x)\nif x<1\nset x=7\nend\nreturn x*3\nend\nlet n=input64\nlet a=1\nlet b=2\nlet c=3\nlet d=4\nlet e=5\nwrite64 f(n)\nexit 0\n'
        check(s,[1],[3])
        check(s,[0],[21])
        print(f'PASS {count} additional v23 differential cases')
if __name__=='__main__':main()
