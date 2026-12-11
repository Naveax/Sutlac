"""AVX512F dispatch: complete array equivalence, tails and fallback controls."""
import os,pathlib,random,struct,subprocess,tempfile
from test_inherited import build,MASK
from test_v14 import main as inherited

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
            code=exe.read_bytes()
            q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v) for v in values),env=env,capture_output=True,timeout=5)
            return (q.returncode,q.stdout,q.stderr),code
        # Identify a real EVEX vextracti64x4, not arbitrary embedded bytes.
        signature=b'\x62\xf3\xfd\x48\x3b\xd8\x01'
        def run(s,values,want,wide=True,status=0):
            nonlocal count
            expected=(status,b''.join(struct.pack('<Q',v) for v in want),b'')
            for mode in (flags,['--avx2'],['--sse2'],['--no-vector']):
                result,code=execute(s,values,mode)
                assert result==expected,(s,values,mode,result,expected)
                if wide and '--no-opt' not in flags:
                    assert (signature in code)==(mode==flags),(mode,s)
            count+=1
        for k in range(160):
            length=[31,32,33,39,47,63,64,65,95,127,129][k%11]
            start=rng.choice([0,1,7,8,15,16,31,32,length-1,length,MASK,rng.randrange(length)])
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
            run(s,[bias,seed,total,start],[want,max(start,length),*a],wide=length>=32 and (not mapping or m.bit_count()<=2))
        for v in range(9):
            t=(v+1)%9
            s='array a[71]\n'+''.join(f'let v{k}=0\n' for k in range(9))
            s+=f'while v{v}<71\nset a[v{v}]=a[v{v}]*3+7\nset v{t}=v{t}+a[v{v}]\nset v{v}=v{v}+1\nend\nwrite64 v{t}\nwrite64 v{v}\nwrite64 a[70]\nexit 0'
            run(s,[],[497,71,7])
        s='array a[71]\nlet i=0\nlet total=0\nwhile i<71\nset a[i]=a[i]*3+7\nset total=total+a[i]\nset i=i+1\nend\nwrite64 total\nexit 0'
        expected,code=execute(s,[],[])
        assert expected==(0,struct.pack('<Q',497),b'')
        # Disable only the AVX512 byte; retain automatic AVX2 detection.
        pattern=b'\xc6\x84\x24'+struct.pack('<I',560+71*8+1)+b'\x01'
        assert code.count(pattern)==1
        exe.write_bytes(code.replace(pattern,pattern[:-1]+b'\x00',1))
        q=subprocess.run([exe],capture_output=True,timeout=5,env=env)
        assert (q.returncode,q.stdout,q.stderr)==expected
        count+=1
        run('array a[32]\nlet i=0\nlet total=0\nwhile i<33\nset total=total+a[i]\nset i=i+1\nend\nexit 0',[],[],False,76)
        print(f'PASS {count} additional v15 differential cases')
if __name__=='__main__':main()
