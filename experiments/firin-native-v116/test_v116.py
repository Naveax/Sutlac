"""V116 floor parity: independent bigint oracle, live locals, default identity."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v109'))
from test_v109 import FLAGS,fixture,words_for,MASK
def build(path,version=116):
    # V110's V80 baseline was the exact V79 compiler with --auto-math.
    source_version=79 if version==80 else version
    src=R.parent/f'firin-native-v{source_version}'/f'firin_v{source_version}.c'
    subprocess.run([os.getenv('CC','cc'),*FLAGS,src,'-o',path],check=True)
def pack(v):return struct.pack('<'+'Q'*len(v),*v)
def floors(n,m,a,b):
    # Independent arbitrary-precision AtCoder-style floor sum.
    z=0
    while True:
        q,a=divmod(a,m);z+=n*(n-1)//2*q
        q,b=divmod(b,m);z+=n*q
        y=a*n+b
        if y<m:return z
        n,b=divmod(y,m);m,a=a,m
def expected(n,i,a,b,c,d,t,s):
    k=max(0,n-i)
    if k:
        first=(a*b+c*d)&MASK;stride=(b+d)&MASK
        t=(first+(k-1)*stride)&MASK
        for j in range(64):s^=(floors(k,1<<j,stride,first)&1)<<j
        a=(a+k)&MASK;c=(c+k)&MASK;i=n
    return (i,a,b,c,d,t,s)
def source():
    return ('let n=input64\nlet a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet i=input64\nlet t=input64\nlet s=input64\n'
    'while i<n\nset t=(a*b)+(c*d)\nset s=s^t\nset a=a+1\nset c=c+1\nset i=i+1\nend\n'
    'write64 i\nwrite64 a\nwrite64 b\nwrite64 c\nwrite64 d\nwrite64 t\nwrite64 s\nexit 0\n')
def main():
    mode=os.getenv('FLOOR_MODE','--floor-v116')
    assert mode in ('--floor-v116','--floor-v116-reduce','--floor-v116-shrd','--floor-v116-branchless','--floor-v116-branchless-reduce','--floor-v116-q1-a','--floor-v116-q1-ab','--floor-v116-period','--floor-v116-period-odd','--floor-v116-period8','--floor-v116-period16','--floor-v116-period-adapt8','--floor-v116-period-adapt12','--floor-v116-period-adapt12-mask128','--floor-v116-period-cost12','--floor-v117-reverse','--floor-v117-reverse-exact12','--floor-v117-exact12')
    rng=random.Random(116116);checks=compiled=equal=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';old=p/'oldcc';build(cc);build(old,115);src=p/'case.stc'
        def comp(text,label,flags,compiler=cc):
            nonlocal compiled
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([compiler,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,(text,flags,q.stderr);compiled+=1
            return ex,q.stderr
        text=source()
        oldbin,_=comp(text,'old',['--auto-v109'],old)
        ex,log=comp(text,'new',['--auto-v109',mode,'--floor-v116-stats'])
        assert b'V116_REPORT sites=1' in log,log
        direct,_=comp(text,'direct',['--no-opt'],old)
        for n in (0,1,2,127,1048575,1048576,1048577,4194304,16777216,1<<32,1<<63,MASK):
            for i in (0,1,n,MASK):
                for stride in (0,1,2,3,22,256,MASK,MASK-2,0x9e3779b97f4a7c15,1<<63,*[rng.getrandbits(64) for _ in range(8)]):
                    a,b,c,t,s=(rng.getrandbits(64) for _ in range(5));d=(stride-b)&MASK
                    v=(n,a,b,c,d,i,t,s);want=pack(expected(n,i,a,b,c,d,t,s));data=pack(v)
                    for binary in (oldbin,ex,*([direct] if max(0,n-i)<=127 else [])):
                        q=subprocess.run([binary],input=data,capture_output=True,timeout=8)
                        assert (q.returncode,q.stdout,q.stderr)==(0,want,b''),(v,binary,q,want)
                    checks+=1
        if mode.startswith(('--floor-v116-period','--floor-v117-')):
            # Force floor path even for zero/power-of-two stride; test
            # lowbit products crossing 2^64, count parity, and live locals.
            forced,log=comp(source(),'forced',['--auto-v109','--no-pair-closed',mode,'--floor-v116-stats'])
            assert b'V116_REPORT sites=1' in log,log
            extra=tuple(1048576+j for j in range(2,16))+tuple(MASK-j for j in range(1,16)) if mode.endswith(('period8','period16')) else ()
            if ('-adapt' in mode or '-cost' in mode):extra=tuple(1048576+j for j in range(1,34))+tuple(1048832+j for j in (-17,-16,-15,-1,0,1,15,16,17))+tuple(MASK-j for j in range(33))
            if mode.startswith('--floor-v117-'):extra=(1048575,1048579,1052671,1052672,1052673,(1<<63)-1,(1<<63)+1,MASK-4095)
            for count in extra+(1048576,1048577,1048578,1048580,1<<32,1<<63,MASK-1,MASK)+((1048579,1048583,(1<<32)-1,(1<<32)+1,(1<<63)-1,(1<<63)+1,MASK-2) if mode.endswith(('-odd','period8','period16')) else ()):
                for stride in (0,1,2,3,22,MASK,1<<20,1<<31,1<<32,1<<43,1<<62,1<<63,3<<62):
                    a,b,c,t,s=(rng.getrandbits(64) for _ in range(5));d=(stride-b)&MASK
                    v=(count,a,b,c,d,0,t,s);want=pack(expected(*[v[j] for j in (0,5,1,2,3,4,6,7)]))
                    q=subprocess.run([forced],input=pack(v),capture_output=True,timeout=8)
                    assert (q.returncode,q.stdout,q.stderr)==(0,want,b''),(v,q,want)
                    checks+=1
        for k in range(64):
            q=subprocess.run([ex],input=b'x'*k,capture_output=True,timeout=5);assert (q.returncode,q.stdout,q.stderr)==(74,b'',b'');checks+=1
        for name in ('largegold','large22','largeneg','scheduled','scheduled_zero','scheduled_pow2','cfg_backedge','coupled_compact','dual_same','constant'):
            text=fixture(name)
            for flags in ([],['--auto-v109'],['--no-opt'],['--no-pair-floor']):
                a,_=comp(text,'old_equal',flags,old);b,_=comp(text,'new_equal',flags);assert a.read_bytes()==b.read_bytes();equal+=1
            for flags in (['--no-opt'],['--no-pair-floor']):
                a,_=comp(text,'old_disabled',flags,old);b,log=comp(text,'new_disabled',[*flags,mode,'--floor-v116-stats'])
                assert b'V116_REPORT sites=0' in log and a.read_bytes()==b.read_bytes();equal+=1
        if ('-adapt' in mode or '-cost' in mode):assert checks==928+13*(75+8),(mode,checks)
        if mode=='--floor-v116-period-adapt12-mask128':
            text=fixture('largegold')
            oldmode='--floor-v116-period-adapt12'
            for flags in (['--auto-v109'],['--auto-v109','--bench-kernel']):
                a,_=comp(text,'mask128_single',[*flags,mode])
                b,_=comp(text,'mask128_last',[*flags,oldmode,mode])
                assert a.read_bytes()==b.read_bytes();equal+=1
                a,_=comp(text,'adapt12_single',[*flags,oldmode])
                b,_=comp(text,'adapt12_last',[*flags,mode,oldmode])
                assert a.read_bytes()==b.read_bytes();equal+=1
        print('V116_NATIVE_REPORT',mode,checks,'paired inputs PASS compiled',compiled,'byte_equal',equal,flush=True)
if __name__=='__main__':main()
