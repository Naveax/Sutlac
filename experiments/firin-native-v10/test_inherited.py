"""Bounded conformance suite; CC selects the host C compiler."""
import os, pathlib, random, struct, subprocess, tempfile
ROOT = pathlib.Path(__file__).resolve().parent
FLAGS = ['-std=c17','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-pedantic','-O2']
MASK = (1 << 64) - 1

def build(path):
    subprocess.run([os.environ.get('CC','cc'), *FLAGS, str(ROOT/'firin_v10.c'), '-o', str(path)], check=True)

def suite():
    with tempfile.TemporaryDirectory() as t:
        p = pathlib.Path(t); compiler=p/'firin'; src=p/'in.stc'; out=p/'out'; build(compiler)
        env=dict(os.environ,PATH=''); count=0
        opt=['--no-opt'] if os.environ.get('FIRIN_NO_OPT') else []
        def compile_source(s):
            out.unlink(missing_ok=True); src.write_bytes(s.encode() if isinstance(s,str) else s)
            return subprocess.run([compiler,src,'-o',out,*opt],env=env,capture_output=True,timeout=5)
        def positive(s, vals, expected, status=0):
            nonlocal count
            r=compile_source(s); assert r.returncode==0,(s,r.stderr)
            b=out.read_bytes(); assert b[:6]==b'\x7fELF\x02\x01'
            assert struct.unpack_from('<H',b,56)[0]==2
            assert struct.unpack_from('<II',b,64)==(1,5)
            assert struct.unpack_from('<II',b,120)==(0x6474e551,6)
            r=subprocess.run([out],input=b''.join(struct.pack('<Q',v) for v in vals),env=env,capture_output=True,timeout=5)
            assert (r.returncode,r.stdout,r.stderr)==(status,b''.join(struct.pack('<Q',v) for v in expected),b''),(s,r.returncode,r.stdout,r.stderr)
            count+=1; return b
        samples=[('exit 0',[],[],0),('write64 18446744073709551615 + 2\nexit 0',[],[1],0),('write64 0 - 1\nexit 0',[],[MASK],0),('write64 8 - 3 - 2\nexit 0',[],[3],0),('write64 1 + 2 * 3\nexit 0',[],[7],0),('write64 3 ^ 1 + 2\nexit 0',[],[0],0),('let n = input64\nwhile n != 0\nset n = n - 1\nend\nwrite64 n\nexit 0',[4],[0],0),('let x = 0\nif 18446744073709551615 < 1\nset x = 1\nelse\nset x = 2\nend\nwrite64 x\nexit 0',[],[2],0),('if 1 == 1\nif 0 != 1\nwrite64 7\nend\nend\nexit 0',[],[7],0),('write64 1 + (2 + (3 + (4 + (5 + (6 + input64)))))\nexit 0',[7],[28],0),('write64 1 + (2 + (3 + (4 + (5 + (6 * (7 + 8))))))\nexit 0',[],[105],0),('write64 input64 + input64\nexit 0',[4,5],[9],0),('write64 input64\nexit 0',[],[],74),('exit 257',[],[],1),('if 1 < 2\nelse\nend\nexit 0',[],[],0)]
        for v in samples:
            b=positive(*v); assert positive(*v)==b
        # All nine local registers, including rbx/rbp, and syscall preservation.
        s=''.join(f'let v{i} = {i+1}\n' for i in range(9))+'write64 '+ '+'.join(f'v{i}' for i in range(9))+' + input64\nexit 0'
        positive(s,[8],[53]); positive('write64 '+'1 + ('*60+'1'+')'*60+'\nexit 0',[],[61])
        rng=random.Random(20261203)
        for _ in range(160):
            a,b,c=(rng.randrange(1<<64) for _ in range(3))
            positive('let a = input64\nlet b = input64\nlet c = input64\nwrite64 (a ^ b) * c + a - b\nexit 0',[a,b,c],[((a^b)*c+a-b)&MASK])
        smoke=(ROOT/'smoke.stc').read_text()
        for n in [0,1,2,7,100,1000]+[rng.randrange(1000) for _ in range(40)]:
            x=1
            for i in range(n): x=((x^i)*6364136223846793005+1)&MASK
            positive(smoke,[n],[x])
        for a,b in [(0,0),(MASK,0),(0,MASK),(MASK,MASK)]+[(rng.randrange(1<<64),rng.randrange(1<<64)) for _ in range(50)]:
            positive('let a = input64\nlet b = input64\nif a < b\nwrite64 1\nelse\nwrite64 0\nend\nif a == b\nwrite64 1\nelse\nwrite64 0\nend\nif a != b\nwrite64 1\nelse\nwrite64 0\nend\nexit 0',[a,b],[int(a<b),int(a==b),int(a!=b)])
        for cmp in ['<','==','!=']:
            for op1,op2 in [('+','^'),('-','*'),('*','-'),('^','+')]:
                for a,b in [(0,0),(MASK,0),(0,MASK),(7,7),(3,5),(5,3)]:
                    apply=lambda op,x,y: {'+':x+y,'-':x-y,'*':x*y,'^':x^y}[op]&MASK
                    cond={'<':a<b,'==':a==b,'!=':a!=b}[cmp]
                    positive(f'let a = input64\nlet b = input64\nif a {cmp} b\nset a = a {op1} b\nelse\nset a = b {op2} a\nend\nwrite64 a\nexit 0',[a,b],[apply(op1,a,b) if cond else apply(op2,b,a)])
        branch=(ROOT/'branch.stc').read_text()
        for n in [0,1,2,7,100,1000]+[rng.randrange(1000) for _ in range(40)]:
            x=1;total=0
            for _ in range(n):
                x=(x*2862933555777941757+3037000493)&MASK
                total=((total+x) if x<2**63 else (total^x))&MASK
            positive(branch,[n],[total])
        # An unselected input64 arm must not consume input.
        positive('let a = 1\nif a == 1\nset a = a + 1\nelse\nset a = a + input64\nend\nwrite64 a\nexit 0',[],[2])
        bad=['','exit','exit -1','exit 1 / 2','exit 1 < 2','exit (1 < 2) + 3','let a = a\nexit 0','let a = 1\nlet a = 2\nexit 0','let while = 1\nexit 0','set x = 3\nexit 0','if 1\nend\nexit 0','if 1 == 1\nexit 0','while 1 == 1\nlet a = 1\nend\nexit 0','else\nexit 0','end\nexit 0','exit 18446744073709551616','exit 1\nexit 2','write64 1 == 2\nexit 0','let a = 1 == 2\nexit 0','exit 1 < 2 < 3','exit '+'('*65+'1'+')'*65,b'exit 0\x00',b' '*65537,'let '+ 'a'*64+' = 1\nexit 0',''.join(f'let a{i} = 0\n' for i in range(10))+'exit 0','if 1 == 1\n'*65+'end\n'*65+'exit 0','write64 1\n'*5000+'exit 0']
        for s in bad:
            r=compile_source(s); assert r.returncode==1 and r.stderr and not out.exists(),(str(s)[:80],r.stderr);count+=1
        for _ in range(200):
            data=bytes(rng.randrange(256) for _ in range(rng.randrange(1,96)))
            r=compile_source(data);assert r.returncode==1 and r.stderr and not out.exists();count+=1
        out.write_bytes(b'keep');src.write_text('exit 0');r=subprocess.run([compiler,src,'-o',out,*opt],env=env,capture_output=True,timeout=5);assert r.returncode==1 and out.read_bytes()==b'keep';count+=1
        print(f'PASS {count} cases (including deterministic reruns and negatives)')
if __name__=='__main__': suite()
