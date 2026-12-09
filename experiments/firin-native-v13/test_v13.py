"""SSE2 map/reduction: randomized scalar differential, tails and negative guards."""
import os,pathlib,random,struct,subprocess,tempfile
from test_inherited import build,MASK
from test_v12 import main as inherited
def main():
    inherited()
    rng=random.Random(20261207);count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
        env=dict(os.environ,PATH='')
        def execute(s,values,mode):
            exe.unlink(missing_ok=True);src.write_text(s)
            r=subprocess.run([c,src,'-o',exe,*mode],env=env,capture_output=True,timeout=5)
            assert r.returncode==0,(s,r.stderr)
            binary=exe.read_bytes()
            r=subprocess.run([exe],input=b''.join(struct.pack('<Q',v) for v in values),env=env,capture_output=True,timeout=5)
            return (r.returncode,r.stdout,r.stderr),binary
        def run(s,values,want,status=0,vector=False):
            nonlocal count
            expected=(status,b''.join(struct.pack('<Q',v) for v in want),b'')
            a,bin1=execute(s,values,flags);b,bin2=execute(s,values,['--no-vector'])
            assert a==b==expected,(s,values,a,b,expected)
            if vector and '--no-opt' not in flags:
                # PAD DQ on xmm registers is emitted by the vector path.
                assert b'\x66\x0f\xd4' in bin1 and b'\x66\x0f\xd4' not in bin2
            count+=1
        for k in range(220):
            length=[1,7,8,9,15,16,17,31,32,33,64,65,127][k%13]
            bound=rng.randrange(length+1) if k%3==0 else length
            start=rng.choice([0,1,max(0,bound-1),bound,bound+1,MASK,rng.randrange(length+1)])
            mul=rng.choice([0,1,2,3,5,8,9,17,1<<63,(1<<63)+1,7,MASK])
            bias=rng.randrange(1<<64);seed=rng.randrange(1<<64);initial=rng.randrange(1<<64)
            op='-' if k%2 else '+';local=k%3!=0;mapping=k%5!=0
            expression=f'a[i]*{mul}{op}'+('bias' if local else str(bias))
            update=f'set a[i]={expression}\n' if mapping else ''
            s=f'array a[{length}]\nlet i=0\nlet total=input64\nlet bias=input64\nlet seed=input64\nwhile i<{length}\nset a[i]=seed+i\nset i=i+1\nend\nset i=input64\nwhile i<{bound}\n{update}set total=total+a[i]\nset i=i+1\nend\nwrite64 total\nwrite64 i\n'
            s+=''.join(f'write64 a[{j}]\n' for j in range(length))+'exit 0'
            a=[(seed+j)&MASK for j in range(length)];total=initial
            for j in range(start,bound):
                if mapping:a[j]=(a[j]*mul+(bias if op=='+' else -bias))&MASK
                total=(total+a[j])&MASK
            run(s,[initial,bias,seed,start],[total,max(start,bound),*a],vector=bound>=8 and (not mapping or mul.bit_count()<=2))
        # All nine possible index-register encodings, including r12 as SIB index.
        for v in range(9):
            t=(v+1)%9
            lets=''.join(f'let v{k}=0\n' for k in range(9))
            s=f'array a[17]\n{lets}while v{v}<17\nset a[v{v}]=a[v{v}]*3+7\nset v{t}=v{t}+a[v{v}]\nset v{v}=v{v}+1\nend\nwrite64 v{t}\nwrite64 v{v}\nwrite64 a[16]\nexit 0'
            run(s,[],[119,17,7],vector=True)
        # Reject unsafe or non-equivalent patterns (must retain scalar bounds/effects).
        run('array a[8]\nlet i=0\nlet x=0\nwhile i<9\nset x=x+a[i]\nset i=i+1\nend\nexit 0',[],[],76)
        run('array a[9]\nlet i=0\nlet x=0\nwhile i<9\nset a[i]=a[i]+i\nset x=x+a[i]\nset i=i+1\nend\nwrite64 x\nexit 0',[],[36])
        run('array a[9]\nlet i=0\nlet x=1\nwhile i<9\nset a[i]=a[i]+x\nset x=x+a[i]\nset i=i+1\nend\nwrite64 x\nexit 0',[],[512])
        run('array a[9]\narray b[9]\nlet i=0\nlet x=0\nwhile i<9\nset a[i]=a[i]+7\nset x=x+b[i]\nset i=i+1\nend\nwrite64 x\nwrite64 a[8]\nexit 0',[],[0,7])
        run('array a[9]\nlet i=0\nlet x=0\nwhile i<9\nif i==4\nbreak\nend\nset a[i]=a[i]+7\nset x=x+a[i]\nset i=i+1\nend\nwrite64 x\nwrite64 i\nexit 0',[],[28,4])
        run('array a[9]\nlet i=0\nlet x=0\nwhile i<9\nset a[i]=a[i]+1\nwrite64 a[i]\nset x=x+a[i]\nset i=i+1\nend\nwrite64 x\nexit 0',[],[1]*9+[9])
        run('array a[9]\nlet i=0\nlet x=0\nwhile i<9\nset a[i]=a[i+1]+7\nset x=x+a[i]\nset i=i+1\nend\nexit 0',[],[],76)
        run('array a[9]\nlet i=0\nlet x=0\nlet r=0\nwhile r<3\nset i=1\nwhile i<9\nset a[i]=a[i]*3+r\nset x=x+a[i]\nset i=i+1\nend\nset r=r+1\nend\nwrite64 x\nwrite64 a[0]\nwrite64 a[8]\nexit 0',[],[48,0,5],vector=True)
        print(f'PASS {count} additional v13 differential cases')
if __name__=='__main__':main()
