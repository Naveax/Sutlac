"""V47 exact two-register LEA synthesis and inherited acceptance."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v46'))
import test_v46
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v47.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
SELECTED=[7,11,13,17,19,21,37,41,73]
def main():
    test_v46.main()
    rng=random.Random(47047)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(source,values,wanted,changed=None):
            nonlocal count
            expected=struct.pack('<'+'Q'*len(wanted),*[v&MASK for v in wanted]);blobs=[]
            for mode in (flags,flags+['--no-super-lea'],flags+['--no-super'],flags+['--no-strength'],['--no-opt']):
                src.write_text(source);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
                assert q.returncode==0,(source,mode,q.stderr)
                blobs.append(exe.read_bytes())
                q=subprocess.run([exe],input=struct.pack('<'+'Q'*len(values),*values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(source,mode,q,expected)
            if changed is not None and '--no-opt' not in flags:assert (blobs[0]!=blobs[1])==changed,source
            count+=1
        for v in range(82):
            for x in (0,MASK,rng.getrandbits(64)):
                check(f'let x=input64\nwrite64 x*{v}\nexit 0\n',[x],[x*v],v in SELECTED)
        for v in SELECTED:
            for depth in (1,2,3,4,5,6,12):
                x=rng.getrandbits(64);expr=f'x*{v}';wanted=x*v
                for _ in range(depth):expr='x+('+expr+')';wanted+=x
                check('let x=input64\nwrite64 '+expr+'\nexit 0\n',[x],[wanted])
            for n in (0,1,2,17,127):
                a=rng.getrandbits(64);value=7
                for i in range(n):value=((value^a)*v+i)&MASK
                source=f'let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=(t^a)*{v}+i\nset i=i+1\nend\nwrite64 t\nwrite64 i\nexit 0\n'
                check(source,[n,a],[value,n],True)
        for v in SELECTED:
            check(f'write64 input64*{v}\nwrite64 input64\nexit 0\n',[7,9],[7*v,9],True)
    print(f'PASS {count} additional v47 differential cases; factors {SELECTED}')
if __name__=='__main__':main()
