"""V58 explicit multiplication policy oracle, all register depths and wrap."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v56'))
import test_v56
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v58.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
FACTORS=[(1<<k)+s for k in range(3,11) for s in (-1,1)]
POLICIES=('legacy','shift','imul')
def main():
    test_v56.main()
    rng=random.Random(58058)
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        for factor in FACTORS+[0,1,2,11,13,45,81,MASK]:
            for depth in (0,1,2,3,4,5,6,12):
                expr=f'x*{factor}'
                for _ in range(depth):expr='x+('+expr+')'
                src.write_text('let x=input64\nwrite64 '+expr+'\nwrite64 x\nexit 0\n')
                bins=[]
                for j,policy in enumerate(POLICIES):
                    ex=p/f'case{j}';ex.unlink(missing_ok=True)
                    subprocess.run([c,src,'-o',ex,*mode,'--mul-policy='+policy],check=True);bins.append(ex)
                if '--no-opt' in mode or factor not in FACTORS or depth>=5:
                    assert len({ex.read_bytes() for ex in bins})==1,(factor,depth)
                else:
                    assert bins[1].read_bytes()!=bins[2].read_bytes(),(factor,depth)
                for x in (0,1,MASK,1<<63,rng.getrandbits(64)):
                    data=struct.pack('<Q',x);expected=struct.pack('<QQ',(x*(factor+depth))&MASK,x)
                    for ex in bins:
                        q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(factor,depth,x,q)
                    count+=1
        # Observable input order and trap behavior preserved; disabling
        # strength/super/LEA disables the new policy without changing old paths.
        src.write_text('write64 input64*7\nwrite64 input64\nexit 0\n')
        for disabled in ('--no-strength','--no-super','--no-super-lea'):
            blobs=[]
            for j,policy in enumerate(POLICIES):
                ex=p/f'case{j}';ex.unlink(missing_ok=True)
                subprocess.run([c,src,'-o',ex,*mode,disabled,'--mul-policy='+policy],check=True)
                blobs.append(ex.read_bytes())
                q=subprocess.run([ex],input=struct.pack('<QQ',3,5),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(0,struct.pack('<QQ',21,5),b'')
            assert len(set(blobs))==1,disabled
        src.write_text('exit 0\n')
        ex=p/'invalid'
        q=subprocess.run([c,src,'-o',ex,'--mul-policy=auto'],capture_output=True)
        assert q.returncode!=0 and not ex.exists()
    print('V58_POLICY_REPORT',count,'differential cases, disabled and invalid policy guards PASS')
if __name__=='__main__':main()
