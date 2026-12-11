"""AVX2 dispatch, SSE2/scalar equivalence, tails and register encodings."""
import os,pathlib,random,struct,subprocess,tempfile
from test_inherited import build,MASK
from test_v13 import main as inherited
def main():
    inherited()
    rng=random.Random(20261207);count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        env=dict(os.environ,PATH='')
        flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
        def execute(s,values,mode):
            exe.unlink(missing_ok=True);src.write_text(s)
            q=subprocess.run([c,src,'-o',exe,*mode],env=env,capture_output=True,timeout=5)
            assert q.returncode==0,(s,q.stderr)
            data=exe.read_bytes()
            q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v) for v in values),env=env,capture_output=True,timeout=5)
            return (q.returncode,q.stdout,q.stderr),data
        def run(s,values,want,vector=True,status=0):
            nonlocal count
            expected=(status,b''.join(struct.pack('<Q',v) for v in want),b'')
            for mode in (flags,['--sse2'],['--no-vector']):
                result,code=execute(s,values,mode)
                assert result==expected,(s,values,mode,result,expected)
                if vector and '--no-opt' not in flags:
                    if mode==flags:
                        assert b'\xc5\xf8\x77' in code and b'\x0f\x01\xd0' in code
                    else:
                        assert b'\xc5\xf8\x77' not in code and b'\x0f\x01\xd0' not in code
            count+=1
        for k in range(180):
            length=[16,17,23,31,32,33,47,63,64,65,127][k%11]
            start=rng.choice([0,1,7,8,15,16,length-1,length,MASK,rng.randrange(length)])
            m=rng.choice([0,1,2,3,5,9,17,1<<63,(1<<63)+1,7,MASK])
            seed,bias,total=(rng.randrange(1<<64) for _ in range(3))
            mapping=k%5!=0;subtract=k%2!=0;local=k%3!=0
            expr=f'a[i]*{m}'+('-' if subtract else '+')+('b' if local else str(bias))
            s=f'array a[{length}]\nlet i=0\nlet b=input64\nlet seed=input64\nlet total=input64\nwhile i<{length}\nset a[i]=seed+i\nset i=i+1\nend\nset i=input64\nwhile i<{length}\n'
            if mapping:s+=f'set a[i]={expr}\n'
            s+='set total=total+a[i]\nset i=i+1\nend\nwrite64 total\nwrite64 i\n'
            s+=''.join(f'write64 a[{j}]\n' for j in range(length))+'exit 0'
            a=[(seed+j)&MASK for j in range(length)];want=total
            for j in range(start,length):
                if mapping:a[j]=(a[j]*m+(-bias if subtract else bias))&MASK
                want=(want+a[j])&MASK
            run(s,[bias,seed,total,start],[want,max(start,length),*a],vector=not mapping or m.bit_count()<=2)
        for v in range(9):
            t=(v+1)%9
            s='array a[33]\n'+''.join(f'let v{k}=0\n' for k in range(9))
            s+=f'while v{v}<33\nset a[v{v}]=a[v{v}]*3+7\nset v{t}=v{t}+a[v{v}]\nset v{v}=v{v}+1\nend\nwrite64 v{t}\nwrite64 v{v}\nwrite64 a[32]\nexit 0'
            run(s,[],[231,33,7])
        # Feature slot beyond all arrays, calls using outgoing argument slots.
        run('fn f(a,b,c,d)\nreturn a+b+c+d\nend\narray a[32]\narray b[4096]\narray c[4096]\narray d[4096]\nlet i=0\nlet total=0\nset d[4095]=123\nwhile i<32\nset a[i]=a[i]*3+7\nset total=total+a[i]\nset i=i+1\nend\nwrite64 f(total,1,2,3)\nwrite64 d[4095]\nexit 0',[],[230,123])
        run('array a[16]\nlet i=0\nlet x=0\nwhile i<17\nset x=x+a[i]\nset i=i+1\nend\nexit 0',[],[],False,76)
        run('array a[32]\nlet i=0\nlet total=0\nlet r=0\nwhile r<5\nset i=0\nwhile i<32\nset a[i]=a[i]*3+r\nset total=total+a[i]\nset i=i+1\nend\nset r=r+1\nend\nwrite64 total\nwrite64 a[31]\nexit 0',[],[32*(0+1+5+18+58),58],vector=False) # v16 may compose the whole nested loop
        # Simulate a false feature result in an otherwise identical auto
        # executable. This tests the runtime branch, not unsupported hardware.
        s='array a[33]\nlet i=0\nlet total=0\nwhile i<33\nset a[i]=a[i]*3+7\nset total=total+a[i]\nset i=i+1\nend\nwrite64 total\nexit 0'
        result,code=execute(s,[],[])
        assert result==(0,struct.pack('<Q',231),b'')
        pattern=b'\xb8\x01\x00\x00\x00\x48\x89\x84\x24'+struct.pack('<I',560+33*8)
        assert code.count(pattern)==1
        exe.write_bytes(code.replace(pattern,b'\xb8\x00'+pattern[2:],1))
        q=subprocess.run([exe],capture_output=True,timeout=5,env=env)
        assert (q.returncode,q.stdout,q.stderr)==result
        count+=1
        print(f'PASS {count} additional v14 differential cases')
if __name__=='__main__':main()
