"""V98 coefficient equivalence extraction, exact native u64 oracle."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v97'))
import test_v97,test_inherited
MASK=(1<<64)-1
def build(path):
    subprocess.run([os.getenv('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v98.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def fixture(k,repeat=1):
    s='let a=input64\nlet b=input64\nlet t=0\n'
    for _ in range(repeat):s+=f'set t=(a*{k})+b\nset a=t+a\n'
    return s+'write64 t\nexit 0\n'
def oracle(k,a,b,repeat):
    for _ in range(repeat):
        t=(a*k+b)&MASK;a=(a+t)&MASK
    return struct.pack('<Q',t)
def main():
    test_v97.main()
    rng=random.Random(98098);checks=compiled=emitted=hits=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc'
        def compile_one(source,label,opts):
            src.write_text(source);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([cc,src,'-o',ex,*opts],capture_output=True)
            assert q.returncode==0,(source,label,q.stderr)
            return ex,q.stderr
        ks=sorted(set(range(256))|{MASK,MASK-1,MASK-2,*[((1<<i)+d)&MASK for i in (8,16,31,32,40,48,63) for d in (-1,1)],*[rng.getrandbits(64) for _ in range(48)]})
        for k in ks:
            repeat=8 if k%8==0 or k>255 else 1;source=fixture(k,repeat);bins=[]
            for label,opts in [('ref',['--no-opt']),('old',[]),('new',['--eq-v98','--eq-v98-stats']),('ssa',['--eq-v98','--eq-v98-stats','--alloc-v91'])]:
                ex,log=compile_one(source,label,opts);bins.append(ex);compiled+=1
                if label in ('new','ssa'):
                    m=re.search(rb'V98_EQ searches=(\d+) cache_hits=(\d+) emitted=(\d+) baseline_model_bytes=(\d+) emitted_bytes=(\d+)',log)
                    assert m,log
                    se,h,em,old,new=map(int,m.groups());hits+=h;emitted+=em
                    if em:assert new<=old+4*em
            for a,b in [(0,0),(1,2),(MASK,MASK),(1<<63,1)]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(4)]:
                data=struct.pack('<2Q',a,b);expected=oracle(k,a,b,repeat)
                for ex in bins:
                    q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(k,a,b,ex,q,expected)
                checks+=1
        # Nested stack values and explicit policy/no-opt ablations.
        source='let a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet e=input64\nlet t=0\nset t=a+(b+(c+(d+(e*23))))\nwrite64 t\nexit 0\n'
        bins=[compile_one(source,label,opts)[0] for label,opts in [('ref',['--no-opt']),('new',['--eq-v98']),('ssa',['--eq-v98','--alloc-v91']),('policy',['--eq-v98','--mul-policy=imul'])]]
        for _ in range(32):
            v=[rng.getrandbits(64) for _ in range(5)];data=struct.pack('<5Q',*v);expected=struct.pack('<Q',(sum(v[:4])+23*v[4])&MASK)
            for ex in bins:
                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(0,expected,b'')
            checks+=1
        assert emitted and hits,(emitted,hits)
        print('V98_NATIVE_REPORT',checks,'paired inputs PASS compiled',compiled,'emitted',emitted,'cache_hits',hits,flush=True)
if __name__=='__main__':main()
