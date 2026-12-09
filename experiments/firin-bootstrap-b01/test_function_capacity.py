"""B01.6 function registry, call graph and capacity policy; real ELF gate."""
import argparse
import pathlib
import struct
import subprocess
import tempfile

MASK=(1<<64)-1
MODES=(['--no-opt'],[],['--no-inline','--no-const-call'],
       ['--auto-v109'],['--ipa-v97'],['--dump-allocation'])

def source(count):
    # Functions can refer to earlier definitions, never a forward reference.
    # Every increment is independently modeled as modulo 2**64.
    if count==0:
        return 'let x=input64\nwrite64 x\nexit 0\n'
    bodies=['fn f0(a)\nreturn a+1\nend\n']
    for i in range(1,count):
        bodies.append(f'fn f{i}(a)\nreturn f{i-1}(a)+1\nend\n')
    bodies.append(f'let a=input64\nlet x=f{count-1}(a)\nwrite64 x\nexit 0\n')
    return ''.join(bodies)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('parent',type=pathlib.Path)
    ap.add_argument('default',type=pathlib.Path)
    ap.add_argument('extended',type=pathlib.Path)
    args=ap.parse_args()
    builds=0
    executions=0
    rejects=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp)
        def comp(exe,text,flags,expect_error=None):
            nonlocal builds,rejects
            src=p/'source.stc';out=p/'output'
            src.write_text(text);out.unlink(missing_ok=True)
            q=subprocess.run([exe.resolve(),src,'-o',out,*flags],
                             capture_output=True,timeout=120)
            if expect_error:
                assert q.returncode==1 and expect_error in q.stderr and not out.exists(),(flags,q.stderr)
                rejects+=1
                return None
            assert q.returncode==0 and out.exists(),(flags,q.stderr)
            builds+=1
            return out.read_bytes(),q.stderr
        def run(binary,count):
            nonlocal executions
            out=p/'run'
            out.write_bytes(binary);out.chmod(0o700)
            for value in (0,1,255,1<<63,MASK-1,MASK):
                q=subprocess.run([out],input=struct.pack('<Q',value),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(0,struct.pack('<Q',(value+count)&MASK),b'')
                executions+=1
        for count in (0,1,8,16):
            for flags in MODES:
                text=source(count)
                a=comp(args.parent,text,flags)
                b=comp(args.default,text,flags)
                c=comp(args.extended,text,flags)
                # The wider opt-in may change the constant-call recursion budget
                # only for deeper calls; all these common cases are <=16.
                assert a==b==c,(count,flags)
                run(b[0],count)
                run(c[0],count)
        for count in (17,32,64):
            for flags in MODES:
                b=comp(args.extended,source(count),flags)
                run(b[0],count)
        for exe,limit in ((args.default,16),(args.extended,64)):
            comp(exe,source(limit+1),['--no-opt'],b'function limit')
        for exe in (args.default,args.extended):
            comp(exe,'fn f(a)\nreturn a\nend\nfn f(a)\nreturn a\nend\nexit 0\n',[],b'reserved or duplicate function')
            comp(exe,'fn f(a)\nreturn g(a)\nend\nfn g(a)\nreturn a\nend\nexit 0\n',[],b'unknown function')
        assert (builds,executions,rejects)==(90,396,6),(builds,executions,rejects)
        print('B01_FUNCTION_CAPACITY',builds,'builds',executions,'executions',rejects,'rejects PASS',flush=True)

if __name__=='__main__':
    main()
