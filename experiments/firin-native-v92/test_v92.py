"""V92 scheduling differential, effect/timing barriers and static guard."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v91'))
import test_v91,test_inherited
from fixtures import fixture,words_for
MASK=(1<<64)-1
def build(path):
    subprocess.run([os.getenv('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v92.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def stress(rng,count):
    source=''.join(f'let {x}=input64\n' for x in 'abcdefgh')+'let t=0\n'
    for i in range(count):
        order=list('abcdefgh');rng.shuffle(order)
        a,b,c,d,e,f,g,h=order
        source+=f'set t=(({a}*{b})+({c}*{d}))^(({e}*{f})+({g}*{h}))^t\n'
        source+=f'set {a}=({a}+{c})^({b}*{d})\n'
    return source+'write64 t\nexit 0\n'
def main():
    test_v91.main()
    rng=random.Random(92092);checks=selected=moved=compiled=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc'
        def compile_one(source,label,opts):
            src.write_text(source);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([cc,src,'-o',ex,*opts],capture_output=True)
            assert q.returncode==0,(label,q.stderr)
            return ex,q.stderr
        def candidates(source,opts):
            nonlocal selected,moved,compiled
            base,_=compile_one(source,'base',['--alloc-v91',*opts])
            ex,log=compile_one(source,'candidate',['--sched-v92','--sched-v92-stats',*opts])
            m=re.search(rb'V92_SCHEDULE selected=(\d+) moved=(\d+) baseline=(\d+) score=(\d+) base_slots=(\d+) slots=(\d+) base_access=(\d+) access=(\d+)',log)
            assert m,log
            mode,changes,old,new,bs,ns,ba,na=map(int,m.groups())
            assert new<=old and ns<=bs and na<=ba
            assert not mode or (new<old and changes>0)
            selected+=bool(mode);moved+=changes;compiled+=1
            return base,ex
        def check(bins,data,timed=False):
            nonlocal checks
            a,b=[subprocess.run([x],input=data,capture_output=True,timeout=5) for x in bins]
            assert (a.returncode,a.stdout[:8] if timed else a.stdout,a.stderr)==(b.returncode,b.stdout[:8] if timed else b.stdout,b.stderr),(data,a,b)
            assert len(a.stdout)==len(b.stdout)
            checks+=1
        for name in ('ssa_dag_1','ssa_dag_8','ssa_dag_128','ssa_seq_1','ssa_seq_8','ssa_seq_128','ssa_mem_1','ssa_mem_8','ssa_mem_128','identity_factor','identity_square','identity_mutation'):
            opts=['--ssa-memory'] if 'mem' in name else []
            for mode in ([],['--ssa-schedule'],['--ssa-reuse'],['--ssa-cost=generic'],['--bench-kernel']):
                bins=candidates(fixture(name),opts+mode)
                for _ in range(8):
                    v=words_for(name,rng.getrandbits(64),rng);check(bins,struct.pack('<'+'Q'*len(v),*v),timed='--bench-kernel' in mode)
            if 'mem' in name:
                bins=candidates(fixture(name),opts+['--virtual-stable'])
                for ix,jx in ((0,0),(0,15),(15,0),(15,15),(16,0),(0,16),(MASK,0)):
                    v=words_for(name,7,rng);v[1]=ix;v[2]=jx;check(bins,struct.pack('<8Q',*v))
        for j in range(24):
            source=stress(rng,1+j*2)
            ref,_=compile_one(source,'ref',['--no-opt'])
            bins=candidates(source,[])
            for _ in range(8):
                data=struct.pack('<8Q',*[rng.getrandbits(64) for _ in range(8)])
                check(bins,data);check((ref,bins[1]),data)
            for n in (0,1,7,8,31,63):check(bins,b'x'*n)
        source='let a=input64\nlet b=input64\nlet t=0\nset t=a*b\nwrite64 t\nset t=t+a\nwrite64 t\nexit 0\n'
        bins=candidates(source,[])
        for _ in range(32):check(bins,struct.pack('<2Q',rng.getrandbits(64),rng.getrandbits(64)))
        print('V92_NATIVE_REPORT',checks,'PASS compiled',compiled,'selected',selected,'moved',moved,flush=True)
if __name__=='__main__':main()
