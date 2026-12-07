"""V48 register chain: independent wrapping oracle, aliases and fallbacks."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v47'))
import test_v47
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v48.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def evaluate(values,first,terms):
    v=values[first]
    for op,rhs in terms:
        b=values[rhs]
        v=({'+':v+b,'-':v-b,'*':v*b,'^':v^b}[op])&MASK
    return v
def expression(first,terms):
    expr=first
    for op,rhs in terms:expr=f'({expr}{op}{rhs})'
    return expr
def main():
    test_v47.main()
    rng=random.Random(48048)
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(s,values,wanted,changed):
            nonlocal count
            expected=struct.pack('<'+'Q'*len(wanted),*wanted);blobs=[]
            for flags in (mode,mode+['--no-register-chain'],mode+['--no-reg-direct'],['--no-opt']):
                src.write_text(s);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*flags],capture_output=True,timeout=5)
                assert q.returncode==0,(s,flags,q.stderr)
                blobs.append(exe.read_bytes())
                q=subprocess.run([exe],input=struct.pack('<'+'Q'*len(values),*values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(s,flags,q,expected)
            if '--no-opt' not in mode:assert (blobs[0]!=blobs[1])==changed,s
            count+=1
        names=list('abcdefghi')
        base=''.join(f'let {x}=input64\n' for x in names)
        suffix=''.join(f'write64 {x}\n' for x in names)+'exit 0\n'
        for j in range(432):
            dst=rng.choice(names);first=rng.choice(names)
            size=rng.choice([1,2,3,4,5,8,16,24])
            rhs=[x for x in names if x!=dst]
            terms=[(rng.choice('+-*^'),rng.choice(rhs)) for _ in range(size)]
            if j%3==0:terms[-1]=(terms[-1][0],dst)
            vals={x:rng.getrandbits(64) for x in names}
            if j%7==0:vals[first]=MASK
            result=dict(vals);result[dst]=evaluate(vals,first,terms)
            s=base+f'set {dst}={expression(first,terms)}\n'+suffix
            check(s,list(vals.values()),list(result.values()),size>=3 and all(x!=dst for _,x in terms))
        # Loops use all nine local registers, preventing LICM/CSE spare-register
        # substitution. Preserve original values across zero trip and wrap.
        loopbase='let n=input64\nlet i=0\nlet t=input64\n'+''.join(f'let {x}=input64\n' for x in 'abcdef')
        terms=[('+','a'),('^','b'),('*','c'),('-','d'),('+','e'),('^','f')]
        for n in (0,1,2,7,17,127):
            vals={x:rng.getrandbits(64) for x in 'tabcdef'}
            result=dict(vals)
            for _ in range(n):result['t']=evaluate(result,'t',terms)
            s=loopbase+f'while i<n\nset t={expression("t",terms)}\nset i=i+1\nend\nwrite64 t\nwrite64 i\nexit 0\n'
            check(s,[n,*vals.values()],[result['t'],n],True)
        # A potentially trapping or effectful expression is never fused.
        s=base+'set a=((a+b)^c)*(d%0)\n'+suffix
        src.write_text(s);exe.unlink(missing_ok=True)
        subprocess.run([c,src,'-o',exe,*mode],check=True)
        q=subprocess.run([exe],input=struct.pack('<9Q',*range(9)),capture_output=True,timeout=5)
        assert q.returncode==75 and not q.stdout
    print(f'PASS {count} additional v48 differential cases; trap preservation PASS')
if __name__=='__main__':main()
