"""New native tests; inherited V88 suite remains independent."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v88'))
import test_v88,test_v85,test_inherited
from fixtures import fixture,words_for
MASK=(1<<64)-1
def build(path):
    subprocess.run([os.getenv('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v89.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def main():
    test_v88.main()
    rng=random.Random(89089);checks=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc'
        def compile_one(source,label,opts):
            src.write_text(source);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([cc,src,'-o',ex,*opts],capture_output=True)
            assert q.returncode==0,(label,q.stderr)
            return ex,q.stderr
        source=test_v85.fixture('fib')
        legacy,_=compile_one(source,'legacy',[])
        huge,_=compile_one(source,'huge',['--matrix-jump'])
        compact,log=compile_one(source,'compact',['--matrix-compact','--matrix-stats'])
        auto,al=compile_one(source,'auto',['--auto-v89','--auto-v89-stats'])
        assert b'V89_FIB_COMPACT' in log and b'V89_FIB_COMPACT' in al,(log,al)
        assert compact.stat().st_size<2048 and compact.stat().st_size*4<huge.stat().st_size
        print('V89_SIZE',legacy.stat().st_size,huge.stat().st_size,compact.stat().st_size,auto.stat().st_size,log.decode().strip(),flush=True)
        for n,i in [(0,0),(0,1),(1,0),(7,0),(8,0),(9,0),(16,0),(127,9),(MASK,MASK-7),(MASK,MASK),(MASK,0),(1<<63,0),(1<<40,1),*[(rng.randrange(300),rng.randrange(300)) for _ in range(100)]]:
            for a,b,c in [(0,0,MASK),(MASK,1,0),tuple(rng.getrandbits(64) for _ in range(3))]:
                v=[n,i,a,b,c];data=struct.pack('<5Q',*v)
                expected=struct.pack('<5Q',*test_v85.oracle('fib',*v))
                for ex in [compact,auto,huge]+([legacy] if max(0,n-i)<=300 else []):
                    q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(v,ex,q)
                checks+=1
        for kind in test_v85.CASES:
            source=test_v85.fixture(kind)
            ex,_=compile_one(source,'other',['--auto-v89'])
            for _ in range(24):
                n,i=rng.randrange(256),rng.randrange(256)
                v=[n,i,*[rng.getrandbits(64) for _ in range(3)]]
                expected=struct.pack('<5Q',*test_v85.oracle(kind,*v))
                q=subprocess.run([ex],input=struct.pack('<5Q',*v),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(kind,v,q)
                checks+=1
        for name in ('empty','ssa_dag_128','ssa_seq_128','ssa_mem_128','identity_mutation','identity_square','affine_sum','affine_bias','mod_runtime_small','simd_add_2048','simd_xor_2048'):
            source=fixture(name)
            ref,_=compile_one(source,'ref',['--no-opt'])
            ex,log=compile_one(source,'auto',['--auto-v89','--auto-v89-stats'])
            if name=='identity_mutation':assert b'V89_AUTO polynomial' in log,log
            if name=='ssa_mem_128':assert b'V89_AUTO virtual' in log,log
            for _ in range(32):
                n=rng.randrange(128) if name.startswith(('simd','affine','mod')) else rng.getrandbits(64)
                v=words_for(name,n,rng);data=struct.pack('<'+'Q'*len(v),*v)
                a=subprocess.run([ref],input=data,capture_output=True,timeout=5)
                b=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert (a.returncode,a.stdout,a.stderr)==(b.returncode,b.stdout,b.stderr),(name,a,b)
                checks+=1
        for short in range(40):
            q=subprocess.run([compact],input=b'x'*short,capture_output=True,timeout=5)
            assert (q.returncode,q.stdout,q.stderr)==(74,b'',b'')
            checks+=1
    print('V89_NATIVE_REPORT',checks,'PASS')
if __name__=='__main__':main()
