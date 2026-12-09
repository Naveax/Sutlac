"""V1 regression plus independent u64 modulo, optimization and spill checks."""
import os, pathlib, random, struct, subprocess, tempfile
from test_inherited import suite, build, MASK
ROOT=pathlib.Path(__file__).resolve().parent

def main():
    suite()
    rng=random.Random(20261204); count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp); compiler=p/'firin'; src=p/'case.stc'; exe=p/'case'; build(compiler)
        opt=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else []
        env=dict(os.environ,PATH='')
        def run(s, values, expected, status=0):
            nonlocal count
            exe.unlink(missing_ok=True);src.write_text(s)
            c=subprocess.run([compiler,src,'-o',exe,*opt],env=env,capture_output=True,timeout=5)
            assert c.returncode==0,(s,c.stderr)
            r=subprocess.run([exe],input=b''.join(struct.pack('<Q',x) for x in values),env=env,capture_output=True,timeout=5)
            assert (r.returncode,r.stdout,r.stderr)==(status,b''.join(struct.pack('<Q',x) for x in expected),b''),(s,values,r.returncode,r.stdout.hex(),expected)
            count+=1
        divisors=[1,2,3,7,33,1000003,2**31-1,2**31,2**32-1,2**32,2**63-1,2**63,2**63+1,MASK-1,MASK]
        for m in divisors:
            for x in [0,1,m-1,m,min(m+1,MASK),MASK, rng.randrange(2**64)]:
                run(f'let x = input64\nwrite64 x % {m}\nexit 0',[x],[x%m])
                run('write64 input64 % input64\nexit 0',[x,m],[x%m])
        for _ in range(160):
            x=rng.randrange(2**64);m=rng.randrange(1,2**64)
            run(f'write64 input64 % {m}\nexit 0',[x],[x%m])
            run('write64 input64 % input64\nexit 0',[x,m],[x%m])
        for d in range(12):
            for m in [3,2**32,2**63,1000003,MASK]:
                x=rng.randrange(2**64)
                for expr,vals in [(f'input64 % {m}',[x]),('input64 % input64',[x,m])]:
                    run('write64 '+'1 + ('*d+expr+')'*d+'\nexit 0',vals,[(d+x%m)&MASK])
        run('write64 input64 % 0\nexit 0',[7],[],75)
        run('write64 input64 % input64\nexit 0',[7,0],[],75)
        run('let x = 1\nif x == 1\nset x = x + 5\nelse\nset x = x % 0\nend\nwrite64 x\nexit 0',[],[6])
        run('write64 17 % 5 * 3 + 1\nexit 0',[],[7])
        for n in [0,1,2,7,100,10000]+[rng.randrange(2000) for _ in range(20)]:
            x=1
            for _ in range(n):x=(x*33+17)%1000003
            run((ROOT/'modulo.stc').read_text(),[n],[x])
        s=''.join(f'let a{i} = {i+1}\n' for i in range(9))+'while a0 < 4\nset a8 = a8 * 6364136223846793005 + 1\nset a0 = a0 + 1\nend\nwrite64 a8\nexit 0'
        x=9
        for _ in range(3):x=(x*6364136223846793005+1)&MASK
        run(s,[],[x])
        # Generalized invariant, fallback for unproven starts/other writes, and wrapping overflow.
        for _ in range(100):
            m=rng.randrange(2,10000000);a=rng.randrange(0,100);b=rng.randrange(0,1000);start=rng.randrange(m);n=rng.randrange(0,200)
            if _%3==0:start=MASK
            if _%5==0:a=MASK
            src_text=f'let n = input64\nlet i = 0\nlet x = {start}\nwhile i < n\nset x = (x * {a} + {b}) % {m}\nset i = i + 1\nend\nwrite64 x\nexit 0'
            x=start
            for j in range(n):x=((x*a+b)&MASK)%m
            run(src_text,[n],[x])
        for extra in ['set x = input64', 'set x = (x * 7 + 3) % 11']:
            src_text='let x = 1\n'+extra+'\nset x = (x * 33 + 17) % 1000003\nwrite64 x\nexit 0'
            x=MASK if extra=='set x = input64' else 10
            run(src_text,[MASK] if extra=='set x = input64' else [],[((x*33+17)&MASK)%1000003])
        print(f'PASS {count} additional v2 cases')
if __name__=='__main__':main()
