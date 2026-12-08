"""Native register allocator candidate: differential, effects, interval pressure."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v89'))
import test_v89,test_inherited
from fixtures import fixture,words_for
MASK=(1<<64)-1
def build(path):
    subprocess.run([os.getenv('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v91.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def main():
    test_v89.main()
    rng=random.Random(91091);checks=0;maxslots=0;coalesced=remat=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc'
        def compile_one(source,label,opts):
            src.write_text(source);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([cc,src,'-o',ex,*opts],capture_output=True)
            assert q.returncode==0,(source,q.stderr)
            return ex,q.stderr
        def check(bins,data,expected=None,timed=False):
            nonlocal checks
            rows=[subprocess.run([x],input=data,capture_output=True,timeout=5) for x in bins]
            a=rows[0]
            for b in rows[1:]:
                assert (a.returncode,a.stdout[:8] if timed else a.stdout,a.stderr)==(b.returncode,b.stdout[:8] if timed else b.stdout,b.stderr),(data,a,b)
                assert len(a.stdout)==len(b.stdout)
            if expected is not None:assert (a.returncode,a.stdout,a.stderr)==expected,(data,a,expected)
            checks+=1
        def candidates(source,extra=()):
            nonlocal maxslots,coalesced,remat
            ref,_=compile_one(source,'ref',['--no-opt',*extra])
            base,_=compile_one(source,'base',['--ssa-native',*extra])
            ex,log=compile_one(source,'candidate',['--alloc-v91','--alloc-v91-stats',*extra])
            m=re.search(rb'V91_ALLOC registers=8 slots=(\d+) spilled=(\d+) remat=(\d+) coalesced=(\d+)',log)
            assert m,log
            slots,spill,r,c=map(int,m.groups());assert slots<=spill
            maxslots=max(maxslots,slots);coalesced+=c;remat+=r
            return [ref,base,ex]
        for name in ('ssa_dag_1','ssa_dag_8','ssa_dag_128','ssa_seq_1','ssa_seq_8','ssa_seq_128','ssa_mem_1','ssa_mem_8','ssa_mem_128','identity_factor','identity_square','identity_mutation'):
            source=fixture(name);opts=['--ssa-memory'] if 'mem' in name else []
            bins=candidates(source,opts)
            for _ in range(32):
                v=words_for(name,rng.getrandbits(64),rng)
                check(bins,struct.pack('<'+'Q'*len(v),*v))
            if 'mem' in name:
                for mode in ('--ssa-virtual','--virtual-stable'):
                    bins=candidates(source,[*opts,mode])
                    for ix,jx in ((0,0),(0,15),(15,0),(15,15),(16,0),(0,16),(MASK,0)):
                        v=words_for(name,7,rng);v[1]=ix;v[2]=jx
                        check(bins,struct.pack('<'+'Q'*len(v),*v))
        for j in range(40):
            source=''.join(f'let {x}=input64\n' for x in 'abcdefgh')+'let t=0\n'
            envops=[]
            for k in range(64):
                dst=rng.choice('abcdefgh t'.replace(' ',''));a=rng.choice('abcdefgh t'.replace(' ',''));op=rng.choice('+-*^')
                b=rng.choice('abcdefgh t'.replace(' ','')) if rng.randrange(2) else str(rng.choice((0,1,3,7,255,MASK,rng.getrandbits(64))))
                envops.append((dst,a,op,b));source+=f'set {dst}=({a}{op}{b})\n'
            source+=''.join(f'write64 {x}\n' for x in 'abcdefgh t'.replace(' ',''))+'exit 0\n'
            bins=candidates(source)
            for _ in range(8):
                vals=[rng.getrandbits(64) for x in 'abcdefgh'];env=dict(zip('abcdefgh',vals));env['t']=0
                for dst,a,op,b in envops:
                    x=env[a];y=env[b] if b in env else int(b)
                    env[dst]=(x+y if op=='+' else x-y if op=='-' else x*y if op=='*' else x^y)&MASK
                expected=struct.pack('<9Q',*(env[x] for x in 'abcdefght'))
                check(bins,struct.pack('<8Q',*vals),(0,expected,b''))
            for short in (0,1,7,8,31,63):
                check(bins,b'x'*short,(74,b'',b''))
        for name in ('ssa_dag_128','ssa_seq_128','ssa_mem_128'):
            source=fixture(name);opts=['--ssa-memory'] if 'mem' in name else []
            for flag in ('--ssa-schedule','--ssa-reuse','--ssa-identity','--ssa-cost=generic','--bench-ssa-tsc','--bench-kernel'):
                if flag=='--bench-ssa-tsc' and 'rdtscp' not in pathlib.Path('/proc/cpuinfo').read_text():continue
                flags=[*opts,flag]
                base,_=compile_one(source,'base',['--ssa-native',*flags])
                ex,log=compile_one(source,'candidate',['--alloc-v91','--alloc-v91-stats',*flags])
                assert b'V91_ALLOC' in log
                for _ in range(16):
                    v=words_for(name,rng.getrandbits(64),rng)
                    check([base,ex],struct.pack('<'+'Q'*len(v),*v),timed=flag.startswith('--bench'))
        assert coalesced and remat
    print('V91_NATIVE_REPORT',checks,'PASS', 'max_slots',maxslots,'coalesced',coalesced,'remat',remat,flush=True)
if __name__=='__main__':main()
