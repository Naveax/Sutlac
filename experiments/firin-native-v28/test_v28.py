"""V28 wrapping immediate and strength selection with inherited native suite."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v24'))
import test_v24
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v28.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def main():
    test_v24.main()
    rng=random.Random(28028)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(s,values,wanted,smaller=False,status=0):
            nonlocal count
            expected=(status,b''.join(struct.pack('<Q',v&MASK) for v in wanted),b'')
            sizes=[]
            for mode in (flags,flags+['--no-strength'],['--no-opt']):
                src.write_text(s);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
                assert q.returncode==0,(s,mode,q.stderr)
                sizes.append(exe.stat().st_size)
                q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v&MASK) for v in values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==expected,(s,mode,q,expected)
            if smaller and '--no-opt' not in flags:assert sizes[0]<sizes[1],(s,sizes)
            count+=1
        vals=[0,1,2,3,4,5,8,9,16,127,128,255,256,2**31-1,2**31,2**32,2**63,2**64-1,2**64-128,2**64-129,2**64-2**31,2**64-2**31-1]
        for op in ('+','-','*','^'):
            for v in vals:
                for depth in (0,1,4,6):
                    x=rng.getrandbits(64);z={'+':x+v,'-':x-v,'*':x*v,'^':x^v}[op]&MASK
                    expr=f'x{op}{v}'
                    for _ in range(depth):expr='x+('+expr+')';z=(z+x)&MASK
                    check('let x=input64\nwrite64 '+expr+'\nexit 0\n',[x],[z])
        for v in (0,1,2,3,5,9,127):
            check(f'let x=input64\nwrite64 x*{v}\nexit 0\n',[MASK],[MASK*v],smaller=True)
        check('let x=input64\nlet a=13\nlet b=19\nwrite64 (x^((a*b+17)*(a+b+11)))*3\nexit 0\n',[7],[(7^11352)*3],smaller=True)
        check('let x=input64\nwrite64 (x%0)*0\nexit 0\n',[7],[],status=75)
        check('write64 input64*0\nwrite64 input64\nexit 0\n',[7,9],[0,9])
        print(f'PASS {count} additional v28 differential cases')
if __name__=='__main__':main()
