"""B01.6b: native array identity and bounds gate."""
import argparse,pathlib,struct,subprocess,tempfile
MASK=(1<<64)-1
MODES=(['--no-opt'],[],['--auto-v109'],['--ssa-memory'],['--ssa-virtual'])
def source(count,length):
    p=''.join(f'array a{i}[{length}]\n' for i in range(count))
    p+='let x=input64\nlet idx=input64\n'
    if not count:return p+'write64 x\nexit 0\n'
    p+=''.join(f'write64 a{i}[idx]\n' for i in range(count))
    p+=''.join(f'set a{i}[idx]=x+{i}\n' for i in range(count))
    p+=''.join(f'write64 a{i}[idx]\n' for i in range(count))
    return p+'exit 0\n'
def main():
    ap=argparse.ArgumentParser()
    for arg in ('parent','default','extended'):ap.add_argument(arg,type=pathlib.Path)
    args=ap.parse_args()
    builds=executions=rejects=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp)
        def comp(exe,src,flags,error=None):
            nonlocal builds,rejects
            f=p/'source.stc';out=p/'out';f.write_text(src);out.unlink(missing_ok=True)
            q=subprocess.run([exe.resolve(),f,'-o',out,*flags],capture_output=True,timeout=120)
            if error:
                assert q.returncode==1 and error in q.stderr and not out.exists(),(flags,q.stderr)
                rejects+=1;return
            assert q.returncode==0 and out.exists(),(flags,q.stderr)
            builds+=1;return out.read_bytes(),q.stderr
        def run(binary,count,length):
            nonlocal executions
            out=p/'run';out.write_bytes(binary);out.chmod(0o700)
            for x,i in ((0,0),(1,length-1),(MASK,0),(1<<63,length-1)):
                q=subprocess.run([out],input=struct.pack('<QQ',x,i),capture_output=True,timeout=5)
                words=([0]*count+[(x+k)&MASK for k in range(count)]) if count else [x]
                assert (q.returncode,q.stdout,q.stderr)==(0,struct.pack('<'+'Q'*len(words),*words),b''),(count,length,x,i,q)
                executions+=1
            if count:
                for i in (length,MASK):
                    q=subprocess.run([out],input=struct.pack('<QQ',7,i),capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout,q.stderr)==(76,b'',b''),(count,length,i,q)
                    executions+=1
        for count,length in ((0,1),(1,1),(2,8),(4,4096)):
            for flags in MODES:
                src=source(count,length)
                a=comp(args.parent,src,flags);b=comp(args.default,src,flags);c=comp(args.extended,src,flags)
                assert a==b==c,(count,length,flags)
                run(b[0],count,length);run(c[0],count,length)
        for count,length in ((5,8),(8,64),(16,4096)):
            for flags in MODES:run(comp(args.extended,source(count,length),flags)[0],count,length)
        for exe,limit in ((args.default,4),(args.extended,16)):
            comp(exe,source(limit+1,1),['--no-opt'],b'array count limit')
            comp(exe,source(1,4097),['--no-opt'],b'array length limit')
            comp(exe,'array a[0]\nexit 0\n',[],b'invalid array length')
            comp(exe,'array a[1]\narray a[1]\nexit 0\n',[],b'reserved or duplicate array')
        assert (builds,executions,rejects)==(75,310,8),(builds,executions,rejects)
        print('B01_ARRAY_CAPACITY',builds,'builds',executions,'executions',rejects,'rejects PASS',flush=True)
if __name__=='__main__':main()
