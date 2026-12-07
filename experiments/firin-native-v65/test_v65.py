"""V65 scheduled SSA differential tests with spill guard and barriers."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v64'))
import test_v64
import test_inherited
MASK=test_inherited.MASK
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v65.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def tree(rng,depth):
    if depth==0 or rng.randrange(5)==0:
        name=rng.choice('abcdefgh');return name,lambda v:v[name]
    a,fa=tree(rng,depth-1);b,fb=tree(rng,depth-1);op=rng.choice('+-*^')
    def calc(v):
        x,y=fa(v),fb(v)
        return (x+y if op=='+' else x-y if op=='-' else x*y if op=='*' else x^y)&MASK
    return '('+a+op+b+')',calc
def fixture(expr,repeat=1):
    return ''.join('let '+x+'=input64\n' for x in 'abcdefgh')+'let t=0\n'+(('set t=t^('+expr+')\n')*repeat)+'write64 t\nexit 0\n'
def main():
    test_v64.main()
    rng=random.Random(65065)
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    checks=moved=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        def compile_modes(source,extra=()):
            nonlocal moved
            src.write_text(source);bins=[]
            for j,opts in enumerate((['--ssa-native'],['--ssa-schedule','--ssa-schedule-stats'],['--no-opt'])):
                ex=p/f'case{j}';ex.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',ex,*mode,*opts,*extra],capture_output=True)
                assert q.returncode==0,(q.stderr,source)
                if j==1 and '--no-opt' not in mode:
                    m=re.search(rb'SSA_SCHEDULE moved=(\d+) baseline_slots=(\d+) candidate_slots=(\d+) accepted_slots=(\d+)',q.stderr)
                    assert m,q.stderr
                    a,b,k,z=map(int,m.groups());assert z<=b
                    if k>b:assert a==0 and z==b
                    moved+=a
                else:assert not q.stderr
                bins.append(ex)
            return bins
        def check(bins,data,status,wanted):
            nonlocal checks
            for ex in bins:
                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(status,wanted,b''),(q,wanted)
            checks+=1
        for j in range(96):
            expr,calc=tree(rng,3+j%4);repeat=1+j%3
            bins=compile_modes(fixture(expr,repeat))
            for _ in range(8):
                values={x:rng.getrandbits(64) for x in 'abcdefgh'}
                data=struct.pack('<8Q',*values.values())
                check(bins,data,0,struct.pack('<Q',calc(values) if repeat&1 else 0))
                check(bins,data[:-1],74,b'')
        expr='(a+b)+((c*d)*(e*f)+g*h)'
        bins=compile_modes(fixture(expr,31))
        data=struct.pack('<8Q',*range(1,9))
        check(bins,data,0,struct.pack('<Q',3+3*4*5*6+7*8))
        bins=compile_modes('let a=input64\nlet b=input64\nlet t=a+b\nwrite64 t\nset t=input64*(a+b)\nwrite64 t\nexit 0\n')
        check(bins,struct.pack('<3Q',1,2,3),0,struct.pack('<2Q',3,9))
        check(bins,struct.pack('<2Q',1,2),74,struct.pack('<Q',3))
        bins=compile_modes(fixture(expr,31),('--bench-kernel',))
        for ex in bins:
            q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
            assert q.returncode==0 and not q.stderr and len(q.stdout)==16 and q.stdout[:8]==struct.pack('<Q',419)
        if '--no-opt' not in mode:assert moved>0
    print('V65_SCHEDULE_REPORT',checks,'differential cases,',moved,'reordered positions, spill guard and timed ABI PASS')
if __name__=='__main__':main()
