"""V86 tiny entry backend: effect/ELF parity and random concrete oracle."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v85'))
import test_v85
import test_inherited
MASK=(1<<64)-1
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v86.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def parse(raw):
    m=re.fullmatch(rb'MICRO_START frame=(\d+) io=(\d+) folded=(\d+) constant_stores=(\d+) code=(\d+)\n',raw)
    assert m,raw
    v=tuple(map(int,m.groups()));assert v[0]==(8 if v[1] else 0)
    return v
def elf_check(ex):
    b=ex.read_bytes()
    assert b[:4]==b'\x7fELF' and b[4:7]==bytes([2,1,1])
    assert struct.unpack_from('<H',b,56)[0]==2
    assert struct.unpack_from('<II',b,64)==(1,5)
    assert struct.unpack_from('<II',b,120)==(0x6474e551,6)
    assert struct.unpack_from('<Q',b,96)[0]==len(b)
    assert struct.unpack_from('<Q',b,104)[0]==len(b)
    assert struct.unpack_from('<Q',b,24)[0]==0x400000+176
    return b
def fixtures():
    yield 'exit','exit 0\n',[],b'',0
    yield 'constant','let a=7\nlet b=11\nlet t=a*b+3\nwrite64 t\nexit 0\n',[],struct.pack('<Q',80),0
    yield 'echo','let a=input64\nwrite64 a\nexit 0\n',[19],struct.pack('<Q',19),0
    yield 'add','let a=input64\nlet b=input64\nlet t=a+b\nwrite64 t\nexit 0\n',[MASK,2],struct.pack('<Q',1),0
    yield 'mul','let a=input64\nlet b=input64\nlet t=(a*7+b)*3\nwrite64 t\nexit 0\n',[MASK,2],struct.pack('<Q',((MASK*7+2)*3)&MASK),0
    yield 'multi_io','let a=input64\nlet b=0\nwrite64 a\nset b=input64\nwrite64 a+b\nexit 0\n',[19,23],struct.pack('<2Q',19,42),0
    yield 'exit_dynamic','let a=input64\nexit a\n',[259],b'',3
def main():
    test_v85.main()
    rng=random.Random(86086);checks=accepted=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        def compile_one(source,name,flags):
            src.write_text(source);ex=p/name;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True)
            assert q.returncode==0,(q.stderr,source)
            elf_check(ex);return ex,q.stderr
        def modes(source):
            nonlocal accepted
            base,_=compile_one(source,'base',[])
            no,_=compile_one(source,'no',['--no-opt'])
            micro,raw=compile_one(source,'micro',['--micro-start','--micro-stats'])
            report=parse(raw);accepted+=1
            assert report[-1]+176==micro.stat().st_size
            return [base,no,micro],report
        def check(bins,data,status,expected):
            nonlocal checks
            for ex in bins:
                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(status,expected,b''),(data,q,expected)
            checks+=1
        for name,source,v,out,status in fixtures():
            bins,report=modes(source)
            check(bins,struct.pack('<'+'Q'*len(v),*v),status,out)
            if name=='constant':assert report[2]>=2 and report[3]>=3
            if name=='echo':
                for k in range(8):check(bins,b'x'*k,74,b'')
            if name=='multi_io':
                check(bins,struct.pack('<Q',19),74,struct.pack('<Q',19))
            if name!='exit':
                assert bins[-1].stat().st_size<bins[0].stat().st_size,(name,report)
        names='abcdt'
        for j in range(100):
            v={x:rng.getrandbits(64) for x in 'abcd'}
            src0=''.join(f'let {x}=input64\n' for x in 'abcd')+'let t=0\n'
            ops=[]
            for k in range(32):
                dst=rng.choice(names);a=rng.choice(names);op=rng.choice('+-*^')
                if rng.randrange(2):b=rng.choice(names)
                else:b=str(rng.choice([0,1,7,9,MASK,rng.getrandbits(64)]))
                ops.append((dst,a,op,b));src0+=f'set {dst}={a}{op}{b}\n'
            src0+='write64 t\nwrite64 a\nwrite64 d\nexit 0\n'
            bins,_=modes(src0)
            for k in range(8):
                env={x:rng.getrandbits(64) for x in 'abcd'};data=struct.pack('<4Q',*env.values());env['t']=0
                for dst,a,op,b in ops:
                    x,y=env[a],env[b] if b in env else int(b)
                    env[dst]=(x+y if op=='+' else x-y if op=='-' else x*y if op=='*' else x^y)&MASK
                check(bins,data,0,struct.pack('<3Q',env['t'],env['a'],env['d']))
        for source in ('let a=input64\nlet t=a%7\nwrite64 t\nexit 0\n','let a=input64\nlet t=a+input64\nwrite64 t\nexit 0\n','let n=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=t+i\nset i=i+1\nend\nwrite64 t\nexit 0\n','array x[16]\nlet a=input64\nlet t=x[a]\nwrite64 t\nexit 0\n'):
            base,_=compile_one(source,'base',[])
            micro,raw=compile_one(source,'micro',['--micro-start','--micro-stats'])
            assert not raw and base.read_bytes()==micro.read_bytes()
        source=next(x[1] for x in fixtures() if x[0]=='add')
        for flag in ('--no-opt','--no-strength','--no-reg-direct','--no-io-fast','--no-const-fold','--no-dce','--ssa-native','--auto-math','--bench-kernel'):
            base,_=compile_one(source,'base',[flag])
            micro,raw=compile_one(source,'micro',[flag,'--micro-start','--micro-stats'])
            assert not raw and base.read_bytes()==micro.read_bytes(),flag
        # Exact same write failure status, including /dev/full.
        bins,_=modes('let a=input64\nwrite64 a\nexit 0\n')
        for ex in bins:
            with open('/dev/full','wb',buffering=0) as out:
                q=subprocess.run([ex],input=struct.pack('<Q',19),stdout=out,stderr=subprocess.PIPE)
            assert (q.returncode,q.stderr)==(74,b'')
    print('V86_MICRO_REPORT',checks,'native cases,',accepted,'micro programs, ELF/NX and write failure PASS')
if __name__=='__main__':main()
