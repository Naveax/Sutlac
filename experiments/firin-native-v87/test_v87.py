"""V87 native timing ABI correctness, original SSA selection and independent oracle."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v86'))
import test_v86
import test_inherited
sys.path.insert(0,str(R.parent/'firin-native-v80'))
from fixtures import fixture,words_for
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v87.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
CASES=('empty','ssa_dag_128','ssa_seq_128','ssa_mem_128','identity_mutation','affine_sum','mod_runtime_small','simd_add_2048')
def selected(name):
    if name.startswith('ssa_mem'):return ['--virtual-stable']
    if name.startswith('ssa_'):return ['--auto-safe']
    if name.startswith('identity_'):return ['--poly-block']
    if name.startswith('affine_'):return ['--affine-power']
    if name.startswith('mod_'):return ['--auto-math']
    return []
def flags():
    return set(next(x.split(':',1)[1] for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('flags')).split())
def main():
    test_v86.main()
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    rng=random.Random(87087);checks=0;features={'rdtscp','constant_tsc','nonstop_tsc'}<=flags()
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);cc=p/'firin';build(cc);src=p/'case.stc'
        for name in CASES:
            src.write_text(fixture(name));bins={}
            extra=selected(name)
            if name=='ssa_mem_128':extra=extra+['--virtual-stable-stats']
            if name.startswith('ssa_') and not name.startswith('ssa_mem'):extra=extra+['--auto-math-stats']
            for label,opts in [('oracle',['--no-opt']),('ordinary',extra),('raw',extra+['--bench-kernel']),('tsc',extra+['--bench-ssa-tsc'])]:
                ex=p/label;ex.unlink(missing_ok=True)
                q=subprocess.run([cc,src,'-o',ex,*opts],capture_output=True)
                assert q.returncode==0,(name,q.stderr)
                if label in ('raw','tsc') and name=='ssa_mem_128':assert b'SSA_STABLE accepted=1' in q.stderr,q.stderr
                if label in ('raw','tsc') and name=='ssa_dag_128':assert b'backend=ssa' in q.stderr,q.stderr
                bins[label]=ex
            for j in range(32):
                n=rng.randrange(128) if name.startswith('simd') or name.startswith('affine') or name.startswith('mod') else rng.getrandbits(64)
                v=words_for(name,n,rng);data=struct.pack('<'+'Q'*len(v),*v)
                q=subprocess.run([bins['oracle']],input=data,capture_output=True,timeout=5)
                assert q.returncode==0 and len(q.stdout)==8 and not q.stderr
                expected=q.stdout
                for label in ('ordinary','raw','tsc'):
                    q=subprocess.run([bins[label]],input=data,capture_output=True,timeout=5)
                    if label=='tsc' and not features and q.returncode==77:continue
                    assert q.returncode==0 and not q.stderr and q.stdout[:8]==expected and len(q.stdout)==(8 if label=='ordinary' else 16),(name,label,q)
                    if label!='ordinary':assert struct.unpack_from('<Q',q.stdout,8)[0]<10**10
                checks+=1
        # New timer must not alter ordinary output or legacy --bench-tsc policy.
        src.write_text(fixture('empty'))
        ex=p/'short';subprocess.run([cc,src,'-o',ex,'--bench-ssa-tsc'],check=True)
        q=subprocess.run([ex],input=b'x',capture_output=True)
        assert q.returncode in ((74,) if features else (74,77)) and not q.stdout
    print('V87_TIMER_REPORT',checks,'paired native inputs, TSC capability',features,'PASS')
if __name__=='__main__':main()
