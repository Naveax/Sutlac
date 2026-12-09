"""V76 SSA reuse, cancellation, dead-value elimination and effect oracle."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v75'))
import test_v75
import test_inherited
MASK=(1<<64)-1
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v76.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
BASE='let a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet t=0\n'
def fixture(kind,count):
    if kind=='dag':
        return BASE+'set t=a\n'+('set t=t^((a*b)+(c*d))\n'*count)+'write64 t\nexit 0\n'
    if kind=='reuse':
        return BASE+('set t=t+((a*b)+(c*d))\n'*count)+'write64 t\nexit 0\n'
    if kind=='mutation':
        return BASE+('set t=t+((a*b)+(c*d))\nset a=a+1\n'*count)+'write64 t\nexit 0\n'
    if kind=='memory':
        return 'array x[16]\narray y[16]\n'+BASE+'set x[a]=c\nset y[b]=d\n'+('set t=t+(x[a]*y[b])\nset t=t^(x[a]*y[b])\nset x[b]=t\n'*count)+'write64 t\nexit 0\n'
    raise ValueError(kind)
def oracle(kind,count,a,b,c,d):
    t=a if kind=='dag' else 0
    if kind=='memory':
        x,y=[0]*16,[0]*16;x[a]=c;y[b]=d
    for _ in range(count):
        if kind=='memory':
            v=x[a]*y[b]&MASK;t=((t+v)&MASK)^v;x[b]=t
        else:
            v=(a*b+c*d)&MASK
            t=(t^v) if kind=='dag' else (t+v)&MASK
            if kind=='mutation':a=(a+1)&MASK
    return t
def main():
    test_v75.main()
    rng=random.Random(76076);checks=accepted=hits=cancel=dead=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        def compile_modes(source,memory=False,extra=(),fallback=False):
            nonlocal accepted,hits,cancel,dead
            src.write_text(source);out=[]
            mem=['--ssa-memory'] if memory else []
            modes=[[],['--no-opt'],['--ssa-native',*mem],['--ssa-reuse',*mem,'--ssa-reuse-stats'],['--ssa-reuse',*mem,'--ssa-schedule','--ssa-reuse-stats']]
            for j,flags in enumerate(modes):
                ex=p/f'case{j}';ex.unlink(missing_ok=True)
                q=subprocess.run([compiler,src,'-o',ex,*flags,*extra],capture_output=True)
                assert q.returncode==0,(q.stderr,source)
                if j>=3 and not fallback:
                    m=re.fullmatch(rb'SSA_REUSE hits=(\d+) cancel=(\d+) dead=(\d+) baseline_slots=(\d+) candidate_slots=(\d+) accepted=([01])\n',q.stderr)
                    assert m,q.stderr
                    h,c,d,b,s,ok=map(int,m.groups());assert ok==(s<=b)
                    if ok:accepted+=1;hits+=h;cancel+=c;dead+=d
                    elif j==3:assert ex.read_bytes()==out[2].read_bytes()
                else:assert not q.stderr,q.stderr
                out.append(ex)
            return out
        def check(bins,data,status,expected,timed=False):
            nonlocal checks
            for ex in bins:
                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert q.returncode==status and not q.stderr,(data,q,expected)
                assert (q.stdout[:len(expected)]==expected and len(q.stdout)==len(expected)+8) if timed and not status else q.stdout==expected,(q,expected)
            checks+=1
        for kind in ('dag','reuse','mutation','memory'):
            for count in (1,2,3,8,9,32,33,128):
                bins=compile_modes(fixture(kind,count),kind=='memory')
                for j in range(32):
                    a,b,c,d=[rng.getrandbits(64) for _ in range(4)]
                    if kind=='memory':a%=16;b=a if j%2 else b%16
                    data=struct.pack('<4Q',a,b,c,d)
                    check(bins,data,0,struct.pack('<Q',oracle(kind,count,a,b,c,d)))
                check(bins,data[:-1],74,b'')
                if kind=='dag' and count==128:
                    assert bins[3].stat().st_size<bins[2].stat().st_size//2
        for j in range(80):
            ops=[];lines=BASE;names='abcdt'
            for _ in range(36):
                dst=rng.choice(names);a=rng.choice(names);b=rng.choice(names);op=rng.choice('+-*^')
                ops.append((dst,a,op,b));lines+=f'set {dst}={a}{op}{b}\n'
                if rng.randrange(4)==0:lines+=f'set {dst}={dst}^{b}^{b}\n'
            bins=compile_modes(lines+''.join(f'write64 {x}\n' for x in names)+'exit 0\n')
            for _ in range(8):
                v={x:rng.getrandbits(64) for x in 'abcd'};data=struct.pack('<4Q',*v.values());v['t']=0
                for dst,a,op,b in ops:
                    x,y=v[a],v[b];v[dst]=(x+y if op=='+' else x-y if op=='-' else x*y if op=='*' else x^y)&MASK
                check(bins,data,0,struct.pack('<5Q',*v.values()))
        bins=compile_modes('let a=input64\nlet b=input64\nlet t=a*b\nwrite64 t\nset a=input64\nset t=a*b\nwrite64 t\nexit 0\n')
        check(bins,struct.pack('<3Q',7,9,11),0,struct.pack('<2Q',63,99))
        check(bins,struct.pack('<2Q',7,9),74,struct.pack('<Q',63))
        bins=compile_modes('array x[16]\nlet a=input64\nlet t=0\nwrite64 t\nset t=x[a]*0\nset t=1\nwrite64 t\nexit 0\n',True)
        check(bins,struct.pack('<Q',16),76,struct.pack('<Q',0))
        check(bins,struct.pack('<Q',15),0,struct.pack('<2Q',0,1))
        bins=compile_modes(fixture('dag',128),extra=('--bench-kernel',))
        check(bins,struct.pack('<4Q',1,2,3,4),0,struct.pack('<Q',1),True)
        bins=compile_modes('let a=input64\nlet t=a%7\nwrite64 t\nexit 0\n',fallback=True)
        check(bins,struct.pack('<Q',19),0,struct.pack('<Q',5))
        assert accepted and hits and cancel and dead,(accepted,hits,cancel,dead)
    print('V76_REUSE_REPORT',checks,'native inputs,',accepted,'accepted allocations,',hits,'reuse hits,',cancel,'cancellations,',dead,'dead definitions PASS')
if __name__=='__main__':main()
