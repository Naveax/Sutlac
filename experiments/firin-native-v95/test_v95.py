"""V95 bounded polynomial synthesis: independent modulo oracle and effects."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v94'))
import test_v94,test_inherited
MASK=(1<<64)-1
def build(path):
    subprocess.run([os.getenv('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v95.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
EXPRS={
'factor3':'((a*b)+(a*c))+(a*d)',
'factor4':'((a*b)+(a*c))+((d*b)+(d*c))',
'squarecross':'((a+b)*(a+b))-((a*a)+(b*b))',
'cubic':'((a*a)*b)+((a*b)*b)',
'zero':'((a*b)+(a*c))-(a*(b+c))',
'diff':'((a*b)+(a*c))-((d*b)+(d*c))',
'mixed':'((a+b)*(c+d))+((a+b)*(c-d))',
'shared':'((a*b)+(a*c))+((a*b)+(a*d))',
}
def fixture(expr,repeat=1,multi=False):
    s=''.join(f'let {x}=input64\n' for x in 'abcd')+'let t=0\n'
    for _ in range(repeat):
        s+=f'set t={expr}\nset a=t+a\nset b=b+d\n'
        if multi:s+='write64 t\n'
    return s+'write64 t\nexit 0\n'
def oracle(expr,words,repeat=1,multi=False):
    env=dict(zip('abcd',words));out=[]
    for _ in range(repeat):
        t=eval(expr,{'__builtins__':{}},env)&MASK
        env['a']=(env['a']+t)&MASK;env['b']=(env['b']+env['d'])&MASK
        if multi:out.append(t)
    out.append(t)
    return struct.pack('<'+'Q'*len(out),*out)
def main():
    test_v94.main()
    rng=random.Random(95095);checks=accepted=rewrites=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc'
        def compile_one(source,label,opts):
            src.write_text(source);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([cc,src,'-o',ex,*opts],capture_output=True)
            assert q.returncode==0,(label,q.stderr)
            return ex,q.stderr
        def candidates(source,extra=()):
            nonlocal accepted,rewrites
            bins=[]
            for label,flags in [('ref',['--no-opt']),('base',['--alloc-v91']),('old',['--alloc-v91','--ssa-identity']),('new',['--super-v95','--super-v95-stats'])]:
                ex,log=compile_one(source,label,[*flags,*extra])
                if label=='new':
                    m=re.search(rb'V95_SUPER accepted=(\d+) rewrites=(\d+) work_before=(\d+) work_after=(\d+) mul_before=(\d+) mul_after=(\d+) baseline_slots=(\d+) slots=(\d+) baseline_score=(\d+) candidate_score=(\d+)',log)
                    assert m,log
                    ok,n,ow,nw,om,nm,bs,ns,bsc,nsc=map(int,m.groups())
                    if ok:assert n and nw<ow and nm<=om and ns<=bs and nsc<bsc
                    accepted+=ok;rewrites+=n if ok else 0
                bins.append(ex)
            return bins
        for name,expr in EXPRS.items():
            for repeat,multi in ((1,False),(8,False),(32,False),(4,True)):
                bins=candidates(fixture(expr,repeat,multi))
                inputs=[(0,0,0,0),(MASK,MASK,MASK,MASK),(1,2,3,4),(1<<63,1<<63,1<<63,1<<63)]
                inputs.extend(tuple(rng.getrandbits(64) for _ in range(4)) for _ in range(24))
                for words in inputs:
                    data=struct.pack('<4Q',*words);expected=oracle(expr,words,repeat,multi)
                    for ex in bins:
                        q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(name,repeat,words,ex,q,expected)
                    checks+=1
                for ex in bins:
                    q=subprocess.run([ex],input=b'x'*31,capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout,q.stderr)==(74,b'',b'')
                checks+=1
        for j in range(40):
            def term(depth):
                if not depth or rng.randrange(4)==0:return rng.choice('abcd') if rng.randrange(3) else str(rng.choice((0,1,2,3,MASK,rng.getrandbits(64))))
                return '('+term(depth-1)+rng.choice('+-*')+term(depth-1)+')'
            expr=term(4);bins=candidates(fixture(expr,3,False))
            for _ in range(8):
                words=tuple(rng.getrandbits(64) for _ in range(4));data=struct.pack('<4Q',*words);expected=oracle(expr,words,3,False)
                for ex in bins:
                    q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout,q.stderr)==(0,expected,b''),(expr,words,q,expected)
                checks+=1
        for expr in EXPRS.values():
            source=fixture(expr,8,False);bins=candidates(source,['--bench-kernel'])
            for _ in range(8):
                words=tuple(rng.getrandbits(64) for _ in range(4));data=struct.pack('<4Q',*words);expected=oracle(expr,words,8,False)
                for ex in bins:
                    q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout[:8],q.stderr,len(q.stdout))==(0,expected,b'',16),(expr,words,q,expected)
                checks+=1
        assert accepted and rewrites,(accepted,rewrites)
        print('V95_NATIVE_REPORT',checks,'paired inputs PASS accepted',accepted,'rewrites',rewrites,flush=True)
if __name__=='__main__':main()
