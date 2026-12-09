"""Independent wrapping arithmetic oracle and SSA rewrite/effect tests."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v76'))
import test_v76
import test_inherited
MASK=(1<<64)-1
BASE='let a=input64\nlet b=input64\nlet c=input64\nlet t=0\n'
CASES=(
 ('factor_add','a*b+a*c',lambda a,b,c:a*b+a*c),
 ('factor_sub','b*a-c*a',lambda a,b,c:b*a-c*a),
 ('factor_mixed','b*a+a*c',lambda a,b,c:b*a+a*c),
 ('square','a*a-b*b',lambda a,b,c:a*a-b*b),
 ('cross','(a+b)*(a+b)-(a-b)*(a-b)',lambda a,b,c:(a+b)**2-(a-b)**2),
 ('cross_commute','(b+a)*(a+b)-(b-a)*(b-a)',lambda a,b,c:(b+a)*(a+b)-(b-a)**2),
)
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v77.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def fixture(expr,count):
    # Inputs change each statement, avoiding trivial CSE across the whole workload.
    return BASE+(('set t=t+('+expr+')\nset a=a+1\n')*count)+'write64 t\nexit 0\n'
def oracle(calc,count,a,b,c):
    t=0
    for _ in range(count):t=(t+calc(a,b,c))&MASK;a=(a+1)&MASK
    return t
def main():
    test_v76.main()
    rng=random.Random(77077);mathchecks=checks=0;totals=[0,0,0]
    for _ in range(100000):
        a,b,c=[rng.getrandbits(64) for _ in range(3)]
        for x,y in ((a*b+a*c,a*(b+c)),(a*b-a*c,a*(b-c)),(a*a-b*b,(a-b)*(a+b)),((a+b)**2-(a-b)**2,4*a*b)):
            assert x&MASK==y&MASK;mathchecks+=1
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        def compile_modes(source,mem=False,extra=(),fallback=False):
            src.write_text(source);out=[];reports=[]
            m=['--ssa-memory'] if mem else []
            modes=[[],['--no-opt'],['--ssa-reuse',*m],['--ssa-identity','--ssa-identity-stats',*m],['--ssa-identity','--ssa-identity-stats','--ssa-schedule',*m]]
            for j,flags in enumerate(modes):
                ex=p/f'case{j}';ex.unlink(missing_ok=True)
                q=subprocess.run([compiler,src,'-o',ex,*flags,*extra],capture_output=True)
                assert q.returncode==0,(q.stderr,source)
                if j>=3 and not fallback:
                    match=re.fullmatch(rb'SSA_IDENTITY factor=(\d+) square=(\d+) cross=(\d+) baseline_slots=(\d+) candidate_slots=(\d+) accepted=([01])\n',q.stderr)
                    assert match,q.stderr
                    f,s,c,b,n,ok=map(int,match.groups())
                    assert ok==int(n<=b and f+s+c>0)
                    if ok:
                        for k,v in enumerate((f,s,c)):totals[k]+=v
                    elif j==3:assert ex.read_bytes()==out[2].read_bytes()
                    reports.append((f,s,c,ok))
                else:assert not q.stderr,q.stderr
                out.append(ex)
            return out,reports
        def check(bins,data,status,expected,timed=False):
            nonlocal checks
            for ex in bins:
                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert q.returncode==status and not q.stderr,(q,data)
                assert (q.stdout[:len(expected)]==expected and len(q.stdout)==len(expected)+8) if timed and not status else q.stdout==expected,(q,expected)
            checks+=1
        for label,expr,calc in CASES:
            bins,reports=compile_modes(BASE+'set t='+expr+'\nwrite64 t\nwrite64 a\nwrite64 b\nwrite64 c\nexit 0\n')
            k=0 if label.startswith('factor') else 1 if label=='square' else 2
            assert reports[0][k]>0 and reports[0][3],(label,reports)
            for a,b,c in [(0,0,0),(1,2,3),(MASK,MASK,1),(1<<63,MASK,0),*[tuple(rng.getrandbits(64) for _ in range(3)) for _ in range(64)]]:
                check(bins,struct.pack('<3Q',a,b,c),0,struct.pack('<4Q',calc(a,b,c)&MASK,a,b,c))
            for count in (1,8,32,128):
                bins,_=compile_modes(fixture(expr,count))
                for _ in range(16):
                    a,b,c=[rng.getrandbits(64) for _ in range(3)]
                    check(bins,struct.pack('<3Q',a,b,c),0,struct.pack('<Q',oracle(calc,count,a,b,c)))
            bins,_=compile_modes(fixture(expr,32),extra=('--bench-kernel',))
            check(bins,struct.pack('<3Q',7,9,11),0,struct.pack('<Q',oracle(calc,32,7,9,11)),True)
        # Shared product, effect boundary, and nonmatching nonlinear shape.
        cases=[
          (BASE+'let x=a*b\nlet y=a*c\nset t=x+y\nwrite64 x\nwrite64 t\nexit 0\n',lambda a,b,c:(a*b,(a*b+a*c))),
          (BASE+'set t=a*b\nwrite64 t\nset t=t+a*c\nwrite64 t\nexit 0\n',lambda a,b,c:(a*b,a*b+a*c)),
          (BASE+'set t=a*b-b*c\nwrite64 t\nexit 0\n',lambda a,b,c:(a*b-b*c,)),
          (BASE+'set t=a*b-c*c\nwrite64 t\nexit 0\n',lambda a,b,c:(a*b-c*c,)),
        ]
        for index,(source,calc) in enumerate(cases):
            bins,reports=compile_modes(source)
            if index!=2:assert not any(reports[0][:3]),reports
            for _ in range(32):
                a,b,c=[rng.getrandbits(64) for _ in range(3)];v=calc(a,b,c)
                check(bins,struct.pack('<3Q',a,b,c),0,struct.pack('<'+'Q'*len(v),*[x&MASK for x in v]))
        source='array x[16]\n'+BASE+'set t=(x[a]*b)+(x[a]*c)\nwrite64 t\nexit 0\n'
        bins,_=compile_modes(source,True)
        check(bins,struct.pack('<3Q',16,7,9),76,b'')
        check(bins,struct.pack('<3Q',15,7,9),0,struct.pack('<Q',0))
        check(bins,struct.pack('<2Q',1,2),74,b'')
        bins,_=compile_modes(BASE+'set t=a%7\nwrite64 t\nexit 0\n',fallback=True)
        check(bins,struct.pack('<3Q',19,0,0),0,struct.pack('<Q',5))
        assert all(totals),totals
    print('V77_IDENTITY_REPORT',mathchecks,'math cases,',checks,'native cases,',totals,'accepted rewrites PASS')
if __name__=='__main__':main()
