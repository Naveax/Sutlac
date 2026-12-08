"""V69 independent coefficient enumeration and native differential checks."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v68'))
import test_v68
import test_inherited
MASK=test_inherited.MASK
FACTORS=(14,22,23,26,29,33,38,39,42,43,49,74,75,77)
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v69.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def coefficients():
    scales=(1,2,4,8)
    atoms={MASK,3,5,9,*[1<<k for k in range(1,64)]}
    unary={0,1,*atoms,*[(a*b)&MASK for a in atoms for b in atoms]}
    old=unary|{1+a+b for a in scales for b in scales}|{1+(1+a)*b for a in scales for b in scales}
    new={(1+a)+(1+b)*k for a in scales for b in scales for k in scales}
    return tuple(sorted(new-old))
def loop(m):
    return f'let n=input64\nlet a=input64\nlet i=0\nlet t=7\nwhile i<n\nset t=(t^a)*{m}\nset t=t+i\nset i=i+1\nend\nwrite64 t\nexit 0\n'
def oracle(n,a,m):
    t=7
    for i in range(n):t=((t^a)*m+i)&MASK
    return t
def main():
    assert coefficients()==FACTORS,coefficients()
    test_v68.main()
    rng=random.Random(69069)
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    checks=changed=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        def compile_modes(source,variants):
            src.write_text(source);out=[]
            for j,opts in enumerate(variants):
                ex=p/f'case{j}';ex.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',ex,*mode,*opts],capture_output=True)
                assert q.returncode==0,(q.stderr,source)
                out.append(ex)
            return out
        def check(bins,data,wanted):
            nonlocal checks
            for ex in bins:
                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(0,wanted,b''),(q,wanted,data)
            checks+=1
        for m in (*FACTORS,0,1,2,7,45,81,127,MASK):
            for depth in (0,1,2,3,4,5,6,12):
                expr=f'x*{m}'
                for _ in range(depth):expr='x+('+expr+')'
                bins=compile_modes('let x=input64\nwrite64 '+expr+'\nwrite64 x\nexit 0\n',[[],['--super-parallel'],['--no-opt']])
                different=bins[0].read_bytes()!=bins[1].read_bytes()
                assert different==(m in FACTORS and depth<5 and '--no-opt' not in mode),(m,depth)
                changed+=different
                for x in (0,1,MASK,1<<63,rng.getrandbits(64)):
                    check(bins,struct.pack('<Q',x),struct.pack('<QQ',(x*(m+depth))&MASK,x))
        for m in FACTORS:
            bins=compile_modes(loop(m),[[],['--super-parallel'],['--no-opt']])
            for n in (0,1,127,20000):
                a=rng.getrandbits(64)
                check(bins,struct.pack('<QQ',n,a),struct.pack('<Q',oracle(n,a,m)))
        for disabled in ('--no-strength','--no-super','--no-super-lea','--mul-policy=shift','--mul-policy=imul'):
            bins=compile_modes('write64 input64*23\nexit 0\n',[[disabled],[disabled,'--super-parallel']])
            assert bins[0].read_bytes()==bins[1].read_bytes(),disabled
            check(bins,struct.pack('<Q',7),struct.pack('<Q',161))
        if '--no-opt' not in mode:assert changed==len(FACTORS)*5
    print('V69_SUPER_REPORT',checks,'differential cases,',changed,'new code shapes,',len(FACTORS),'coefficients PASS')
if __name__=='__main__':main()
