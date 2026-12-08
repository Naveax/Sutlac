import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v87'))
import test_v87,test_v85,test_inherited
from fixtures import fixture,words_for
def build(path):
    subprocess.run([os.getenv('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v88.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def main():
    test_v87.main()
    rng=random.Random(88090);checks=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc';profile=R/'cost_profile.txt'
        def compile_one(name,opts,ok=True):
            ex=p/name;ex.unlink(missing_ok=True)
            q=subprocess.run([cc,src,'-o',ex,*opts],capture_output=True)
            assert (q.returncode==0)==ok,(q.returncode,q.stderr)
            return ex,q.stderr
        for name in ('ssa_dag_128','ssa_seq_128','ssa_mem_128'):
            src.write_text(fixture(name))
            ref,_=compile_one('ref',['--no-opt'])
            cand,log=compile_one('candidate',['--ssa-cost=generic','--ssa-cost-stats',*(['--ssa-memory'] if 'mem' in name else []),'--cost-profile='+str(profile)])
            assert b'V88_COST_PROFILE accepted' in log and b'SSA_COST selected=' in log,log
            for i in range(64):
                v=words_for(name,rng.getrandbits(64),rng);data=struct.pack('<'+'Q'*len(v),*v)
                a=subprocess.run([ref],input=data,capture_output=True,timeout=5)
                b=subprocess.run([cand],input=data,capture_output=True,timeout=5)
                assert (a.returncode,a.stdout,a.stderr)==(b.returncode,b.stdout,b.stderr);checks+=1
        bad=p/'bad';tokens=profile.read_text().split();tokens[1]=str(int(tokens[1])^1);bad.write_text(' '.join(tokens))
        _,log=compile_one('bad-ex',['--ssa-cost=generic','--cost-profile='+str(bad)],False)
        assert b'CPU mismatch' in log
        tokens=profile.read_text().split();tokens[-1]='65';bad.write_text(' '.join(tokens))
        _,log=compile_one('bad-ex',['--ssa-cost=generic','--cost-profile='+str(bad)],False)
        assert b'invalid cost weight' in log
        for kind in ('fib','triangle'):
            src.write_text(test_v85.fixture(kind))
            ref,_=compile_one('ref',['--no-opt'])
            cand,log=compile_one('candidate',['--matrix-budget','--matrix-stats'])
            print('V88_MATRIX',kind,log.decode().strip(),'file_bytes',cand.stat().st_size)
            assert (b'MATRIX_BUDGET rejected' if kind=='fib' else b'MATRIX_JUMP') in log,log
            for n in (0,1,2,3,7,31,128,1024):
                for i in range(16):
                    v=[n,0,*[rng.getrandbits(64) for _ in range(3)]]
                    data=struct.pack('<5Q',*v)
                    a=subprocess.run([ref],input=data,capture_output=True,timeout=5)
                    b=subprocess.run([cand],input=data,capture_output=True,timeout=5)
                    expected=struct.pack('<5Q',*test_v85.oracle(kind,*v))
                    assert (a.returncode,a.stdout,a.stderr)==(b.returncode,b.stdout,b.stderr)==(0,expected,b'');checks+=1
    print('V88_NATIVE_REPORT',checks,'paired inputs PASS; two invalid profiles rejected')
if __name__=='__main__':main()
