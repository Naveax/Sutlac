"""B01.6c actual scalar stack-local ELF gate."""
import argparse,pathlib,struct,subprocess,tempfile
MASK=(1<<64)-1
def wide(n):
    return ''.join(f'let v{i}='+('input64' if i==0 else str(i))+'\n' for i in range(n))+'write64 '+'+'.join(f'v{i}' for i in range(n))+'\nexit 0\n'
def fn(n):
    return 'fn f(a,b)\n'+''.join(f'let v{i}={i}\n' for i in range(n-2))+'return a+b+'+'+'.join(f'v{i}' for i in range(n-2))+'\nend\nlet x=input64\nwrite64 x+f(x,3)\nexit 0\n'
def arr(n):
    return 'array a[4096]\nlet x=input64\nlet i=input64\n'+''.join(f'let v{k}={k}\n' for k in range(n-2))+'set a[i]=x\nwrite64 a[i]+'+'+'.join(f'v{k}' for k in range(n-2))+'\nexit 0\n'
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('default',type=pathlib.Path);ap.add_argument('wide',type=pathlib.Path)
    args=ap.parse_args()
    builds=runs=rejects=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);src=p/'in.stc';out=p/'out'
        def comp(exe,source,flags=('--no-opt',),error=None):
            nonlocal builds,rejects
            src.write_text(source);out.unlink(missing_ok=True)
            q=subprocess.run([exe.resolve(),src,'-o',out,*flags],capture_output=True,timeout=120)
            if error:
                assert q.returncode==1 and error in q.stderr and not out.exists(),q.stderr
                rejects+=1;return
            assert q.returncode==0 and out.exists(),q.stderr
            builds+=1;return out.read_bytes()
        def run(binary,words,want,status=0):
            nonlocal runs
            out.write_bytes(binary);out.chmod(0o700)
            q=subprocess.run([out],input=struct.pack('<'+'Q'*len(words),*words),capture_output=True,timeout=5)
            assert (q.returncode,q.stdout,q.stderr)==(status,struct.pack('<'+'Q'*len(want),*want),b''),q
            runs+=1
        for n in (3,9,10,16,31):
            cases=[(wide(n),lambda x:(x+n*(n-1)//2)&MASK),
                   (fn(n),lambda x:(2*x+3+(n-2)*(n-3)//2)&MASK),
                   (arr(n),lambda x:(x+(n-2)*(n-3)//2)&MASK)]
            for i,(source,oracle) in enumerate(cases):
                for exe in ((args.default,args.wide) if n<=9 else (args.wide,)):
                    b=comp(exe,source)
                    for x in (0,1,1<<63,MASK):
                        run(b,[x,4095] if i==2 else [x],[oracle(x)])
                    if i==2:run(b,[7,4096],[],76)
        source=('fn f(a,b)\nreturn a+b\nend\nlet x=input64\nlet i=0\n'+
                ''.join(f'let v{k}={k}\n' for k in range(29))+
                'while i<3\nset v28=v28+f(x,i)\nset i=i+1\nend\n'
                'if v28!=0\nset v27=v28%17\nelse\nset v27=0\nend\n'
                'write64 v28\nwrite64 v27\nwrite64 u64(u8(x))\nexit 0\n')
        b=comp(args.wide,source)
        for x in (0,1,255,256,MASK):
            v=(28+3*x+3)&MASK
            run(b,[x],[v,v%17,x&255])
        b=comp(args.wide,'let x=input64\nlet y=input64\nwrite64 x%y\nexit 0\n')
        run(b,[1,0],[],75);run(b,[1],[],74)
        for exe,n in ((args.default,10),(args.wide,32)):
            comp(exe,wide(n),error=b'reserved, duplicate or too many variables')
        comp(args.wide,wide(9),flags=(),error=b'wide locals require --no-opt only')
        comp(args.wide,wide(9),flags=('--no-opt','--auto-v109'),error=b'wide locals require --no-opt only')
        assert (builds,runs,rejects)==(23,98,4),(builds,runs,rejects)
        print('B01_STACK_LOCALS',builds,'builds',runs,'executions',rejects,'rejects PASS',flush=True)
if __name__=='__main__':main()
