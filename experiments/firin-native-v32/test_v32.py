"""V32 bounded multiplication synthesis, independent modulo oracle."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v31'))
import test_v31
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v32.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def main():
    test_v31.main()
    rng=random.Random(32032)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(s,values,wanted,changed=None,status=0):
            nonlocal count
            expected=(status,b''.join(struct.pack('<Q',v&MASK) for v in wanted),b'')
            blobs=[]
            for mode in (flags,flags+['--no-super'],['--no-opt'],flags+['--no-strength']):
                src.write_text(s);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
                assert q.returncode==0,(s,mode,q.stderr)
                blobs.append(exe.read_bytes())
                q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v&MASK) for v in values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==expected,(s,mode,q,expected)
            if changed is not None and '--no-opt' not in flags:assert (blobs[0]!=blobs[1])==changed,s
            count+=1
        selected=[6,10,12,15,18,20,25,27,36,40,45,72,81,144,160,2304,MASK-2,MASK-4,MASK-8]
        fallback=[0,1,2,3,5,9,11,13,127,128,2**31,2**63,MASK]
        for v in selected+fallback:
            for depth in (0,1,3,6):
                for x in (0,MASK,rng.getrandbits(64)):
                    expr=f'x*{v}';wanted=x*v
                    for _ in range(depth):expr='x+('+expr+')';wanted+=x
                    # Scratch rsi/rdi and spilled r11 are valid LEA registers.
                    check('let x=input64\nwrite64 '+expr+'\nexit 0\n',[x],[wanted],changed=v in selected)
        for _ in range(96):
            v=rng.getrandbits(64);x=rng.getrandbits(64)
            check(f'let x=input64\nwrite64 x*{v}\nexit 0\n',[x],[x*v])
        for n in (0,1,2,17,127):
            s='let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=(t^a)*45+i\nset i=i+1\nend\nwrite64 t\nexit 0\n'
            v=7
            for i in range(n):v=((v^13)*45+i)&MASK
            check(s,[n,13],[v],changed=True)
        check('write64 input64*45\nwrite64 input64\nexit 0\n',[7,9],[315,9],changed=True)
        check('let x=input64\nwrite64 (x%0)*45\nexit 0\n',[7],[],status=75)
        print(f'PASS {count} additional v32 differential cases')
if __name__=='__main__':main()
