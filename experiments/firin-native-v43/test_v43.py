"""V43 AVX512F progression, all observable local outputs and independent oracle."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v42'))
import test_v42
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v43.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def main():
    test_v42.main()
    rng=random.Random(43043)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(s,values,wanted,changed):
            nonlocal count
            expected=(0,b''.join(struct.pack('<Q',v&MASK) for v in wanted),b'')
            blobs=[]
            for mode in (flags,flags+['--no-pair-avx512'],flags+['--avx2'],flags+['--no-pair-avx2'],flags+['--sse2'],flags+['--no-pair-simd'],flags+['--no-vector'],flags+['--no-pair-loop'],['--no-opt']):
                src.write_text(s);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
                assert q.returncode==0,(s,mode,q.stderr)
                blobs.append(exe.read_bytes())
                q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v&MASK) for v in values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==expected,(s,mode,q,expected)
            if '--no-opt' not in flags:assert (blobs[0]!=blobs[1])==changed,s
            count+=1
        base='let n=input64\nlet a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet i=input64\nlet t=input64\nlet s=input64\n'
        body='while i<n\nset t=(a*b)+(c*d)\nset s=s^t\nset a=a+1\nset c=c+1\nset i=i+1\nend\n'
        suffix='write64 t\nwrite64 s\nwrite64 a\nwrite64 b\nwrite64 c\nwrite64 d\nwrite64 i\nwrite64 n\nexit 0\n'
        for k in range(448):
            start=rng.choice([0,1,17,MASK-255,MASK-17])
            delta=rng.choice([0,1,2,3,4,5,6,7,8,9,15,16,17,30,31,32,33,39,40,41,63,64,65,79,80,81,95,96,97,127,128,129,255])
            end=min(MASK,start+delta)
            if k%11==0:end=max(0,start-1)
            a,b,c0,d,t,s=[rng.getrandbits(64) for _ in range(6)]
            if k%7==0:d=(-b)&MASK
            if k%13==0:a=c0=MASK
            vals=[end,a,b,c0,d,start,t,s]
            aa,cc,tt,ss=a,c0,t,s
            for _ in range(start,end):
                tt=(aa*b+cc*d)&MASK;ss^=tt;aa=(aa+1)&MASK;cc=(cc+1)&MASK
            check(base+body+suffix,vals,[tt,ss,aa,b,cc,d,max(start,end),end],True)
        # A different increment, alias, or extra observation rejects fusion.
        for n in (0,1,3,4,17):
            a,b,c0,d,start,t,s=7,9,11,13,0,23,29
            aa,cc,tt,ss=a,c0,t,s
            for _ in range(n):tt=(aa*b+cc*d)&MASK;ss^=tt;aa=(aa+2)&MASK;cc=(cc+1)&MASK
            check(base+body.replace('set a=a+1','set a=a+2')+suffix,[n,a,b,c0,d,start,t,s],[tt,ss,aa,b,cc,d,n,n],False)
        # Force every residue with at least four AVX512 groups. Independent
        # scalar oracle and explicit AVX2 / SSE2 / scalar comparisons.
        for rem in range(16):
            n=64+rem;a,b,c0,d,t,s=[rng.getrandbits(64) for _ in range(6)]
            aa,cc,tt,ss=a,c0,t,s
            for _ in range(n):
                tt=(aa*b+cc*d)&MASK;ss^=tt;aa=(aa+1)&MASK;cc=(cc+1)&MASK
            check(base+body+suffix,[n,a,b,c0,d,0,t,s],[tt,ss,aa,b,cc,d,n,n],True)
        cpu_flags=next(x.split(':',1)[1].split() for x in pathlib.Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('flags'))
        print('AVX512F_HOST '+('available' if 'avx512f' in cpu_flags else 'fallback'))
        print(f'PASS {count} additional v43 differential cases')
if __name__=='__main__':main()
