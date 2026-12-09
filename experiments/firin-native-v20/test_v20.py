"""V20: live/dead assignments across CFG, effects and measurement ABI."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v19'))
import test_v19
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v20.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def main():
    test_v19.main()
    rng=random.Random(20020)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def execute(s,values,mode):
            src.write_text(s);exe.unlink(missing_ok=True)
            q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
            assert q.returncode==0,(s,mode,q.stderr)
            q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v&MASK) for v in values),capture_output=True,timeout=5)
            return (q.returncode,q.stdout,q.stderr),exe.read_bytes()
        def check(s,values,wanted,status=0,smaller=False):
            nonlocal count
            expected=(status,b''.join(struct.pack('<Q',v&MASK) for v in wanted),b'')
            a,ab=execute(s,values,flags);b,bb=execute(s,values,flags+['--no-dce']);u,_=execute(s,values,['--no-opt'])
            assert a==b==u==expected,(s,values,a,b,u,expected)
            if smaller and '--no-opt' not in flags:assert len(ab)<len(bb),(len(ab),len(bb),s)
            count+=1
        for k in range(160):
            x=rng.getrandbits(64);y=rng.getrandbits(64);n=rng.randrange(20)
            s='let x=input64\nlet y=input64\nlet n=input64\nlet i=0\nlet junk=0\nlet t=0\n'
            s+='set junk=x*7+y\nwhile i<n\nset junk=x*9+i\nif i<3\nset t=t+x\nelse\nset t=t+y\nend\nset i=i+1\nend\n'
            s+='set junk=x^y\nwrite64 t\nexit 0\n'
            check(s,[x,y,n],[min(n,3)*x+max(0,n-3)*y],smaller=True)
        check('let x=0\nset x=input64\nwrite64 input64\nexit 0\n',[5,7],[7])
        check('let x=0\nset x=1%0\nexit 0\n',[],[],75)
        check('array a[1]\nlet x=0\nset x=a[1]\nexit 0\n',[],[],76)
        check('fn f(a)\nreturn a%0\nend\nlet x=0\nset x=f(5)\nexit 0\n',[],[],75)
        check('let x=3\nlet y=4\nlet n=input64\nif n<1\nset x=y\nend\nwrite64 x\nexit 0\n',[1],[3])
        check('let x=3\nlet y=4\nlet n=input64\nif n<1\nset x=y\nend\nwrite64 x\nexit 0\n',[0],[4])
        check('let x=0\nlet i=0\nwhile i<5\nset x=x+i\nset i=i+1\nend\nwrite64 x\nexit 0\n',[],[10])
        check('let x:u8=u8(1)\nset x=x+u8(255)\nexit 0\n',[],[],smaller=True)
        for name in ('array','array_state'):
            s=(R.parent/'firin-native-v16'/(name+'.stc')).read_text()
            for n in (0,1,17,2000):
                a,_=execute(s,[n],flags);b,_=execute(s,[n],flags+['--bench-kernel'])
                assert a[0]==b[0]==0 and a[1]==b[1][:8] and len(b[1])==16 and not b[2]
                assert struct.unpack_from('<Q',b[1],8)[0]>0
        print(f'PASS {count} additional v20 differential cases and 8 timer checks')
if __name__=='__main__':main()
