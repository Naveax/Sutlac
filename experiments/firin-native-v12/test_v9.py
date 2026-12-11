"""Fixed-width unsigned arithmetic, explicit casts, ABI, and dead-function elimination."""
import os,pathlib,random,struct,subprocess,tempfile
from test_inherited import build,MASK
from test_v8 import main as inherited
ROOT=pathlib.Path(__file__).resolve().parent
def main():
    inherited()
    rng=random.Random(20261207);count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
        env=dict(os.environ,PATH='')
        def compile_source(s,mode=None):
            exe.unlink(missing_ok=True);src.write_text(s)
            return subprocess.run([c,src,'-o',exe,*(flags if mode is None else mode)],env=env,capture_output=True,timeout=5)
        def run(s,values,expected,status=0):
            nonlocal count
            r=compile_source(s);assert r.returncode==0,(s,r.stderr)
            r=subprocess.run([exe],input=b''.join(struct.pack('<Q',v) for v in values),env=env,capture_output=True,timeout=5)
            assert (r.returncode,r.stdout,r.stderr)==(status,b''.join(struct.pack('<Q',v) for v in expected),b''),(s,values,r.returncode,r.stdout.hex(),expected)
            count+=1
        for bits in (8,16,32):
            t=f'u{bits}';mask=(1<<bits)-1
            for x in (0,1,mask,mask+1,mask+2,MASK,1<<63):
                run(f'write64 u64({t}(input64))\nexit 0',[x],[x&mask])
            for op in ('+','-','*','^','%','<','==','!='):
                for j in range(20):
                    a,b=rng.randrange(1<<64),rng.randrange(1<<64)
                    if j<5:a=[0,1,mask,mask+1,MASK][j];b=[1,mask,1,mask+2,MASK][j]
                    x,y=a&mask,b&mask
                    if op=='%' and y==0: b=1;y=1
                    f=f'fn calc(a:{t},b:{t})->'+('bool' if op in ('<','==','!=') else t)+f'\nreturn a{op}b\nend\n'
                    base=f+'let a:'+t+'='+t+'(input64)\nlet b:'+t+'='+t+'(input64)\n'
                    if op in ('<','==','!='):
                        want=int({'<':x<y,'==':x==y,'!=':x!=y}[op])
                        run(base+'if calc(a,b)\nwrite64 1\nelse\nwrite64 0\nend\nexit 0',[a,b],[want])
                    else:
                        want={'+':x+y,'-':x-y,'*':x*y,'^':x^y,'%':x%(y or 1)}[op]&mask
                        run(base+'write64 u64(calc(a,b))\nwrite64 u64(a)\nwrite64 u64(b)\nexit 0',[a,b],[want,x,y])
            run(f'write64 u64({t}(input64)%{t}(input64))\nexit 0',[123,1<<bits],[],75)
            run(f'let x:{t}={t}({mask})\nset x=x+{t}(1)\nwrite64 u64(x)\nexit 0',[],[0])
            # Intermediate overflow must normalize before a comparison or modulo.
            run(f'if ({t}({mask})+{t}(1))=={t}(0)\nwrite64 1\nelse\nwrite64 0\nend\nexit 0',[],[1])
            run(f'write64 u64(({t}({mask})+{t}(2))%{t}(3))\nexit 0',[],[1])
            # Old CMOV arithmetic diamond is not valid for an unnormalized narrow result.
            f=f'fn choose(a:{t},b:{t})->{t}\nif a<b\nreturn a+b\nelse\nreturn a*b\nend\nend\n'
            for a,b in [(mask-1,mask),(mask,mask),(0,mask)]:
                run(f+f'write64 u64(choose({t}(input64),{t}(input64)))\nexit 0',[a,b],[(a+b if a<b else a*b)&mask])
            for depth in range(12):
                expr=f'{t}(input64)+{t}(input64)'
                run('write64 '+'1+('*depth+'u64('+expr+')'+')'*depth+'\nexit 0',[mask,2],[depth+1])
        run('fn f(a:u8)->u32\nreturn u32(a)+u32(65536)\nend\nfn g(a:u64)->u16\nreturn u16(f(u8(a)))\nend\nwrite64 u64(g(input64))\nexit 0',[MASK],[255])
        run('fn drop(a:u8,b:u8)->u8\nreturn a\nend\nwrite64 u64(drop(u8(input64),u8(input64)))\nwrite64 input64\nexit 0',[257,999,7],[1,7])
        run('fn f(a:u8)->u8\nreturn a+a\nend\nlet x:u8=u8(input64)\nwrite64 u64(f(x))\nexit 0',[200],[144])
        run('let x:u32=u32(4294967295)\nlet y:u16=u16(x)\nlet z:u8=u8(y)\nwrite64 u64(z)\nexit 0',[],[255])
        for n in [0,1,2,7,100,10000]:
            x=1
            for _ in range(n):x=(x*1664525+1013904223)&0xffffffff
            run((ROOT/'width.stc').read_text(),[n],[x])
        bad=['let x:u8=1\nexit 0','let x:u16=u8(1)\nexit 0','let x:u32=u32(1)\nset x=1\nexit 0','write64 u8(1)\nexit 0','exit u8(1)','write64 u64(true)\nexit 0','let x:u8=u8(false)\nexit 0','let x:u8=u8(1,2)\nexit 0','let x:u8=u8()\nexit 0','let x:u8=u8(1)+u16(2)\nexit 0','let x:bool=u8(1)==1\nexit 0','let x:bool=u8(1)<u16(2)\nexit 0','fn f(a:u8)->u16\nreturn a\nend\nexit 0','fn f(a:u8)->u8\nreturn a\nend\nwrite64 u64(f(1))\nexit 0','let u32=1\nexit 0','fn u8()\nreturn 1\nend\nexit 0','let x:u8=u8(1)\nif x\nend\nexit 0','fn unused(a:u8)->u8\nreturn true\nend\nexit 0']
        for s in bad:
            r=compile_source(s);assert r.returncode==1 and r.stderr and not exe.exists(),(s,r.stderr);count+=1
        # Even unused functions are type checked. All emitted calls need valid
        # targets; unreferenced definitions can be omitted only after verification.
        base='fn leaf(a)\nreturn a+1\nend\nfn live(a)\nreturn leaf(a)+2\nend\nwrite64 live(input64)\nexit 0'
        dead='fn unused(a)\nreturn a*987654321\nend\n'
        for mode in ([],['--no-inline'],['--no-opt']):
            r=compile_source(base,mode);assert r.returncode==0,r.stderr;size=exe.stat().st_size
            r=compile_source(dead+base,mode);assert r.returncode==0,r.stderr
            assert (exe.stat().st_size==size) == (mode!=['--no-opt'])
            r=subprocess.run([exe],input=struct.pack('<Q',4),capture_output=True,check=True,timeout=5)
            assert r.stdout==struct.pack('<Q',7);count+=1
        print(f'PASS {count} additional v9 cases')
if __name__=='__main__':main()
