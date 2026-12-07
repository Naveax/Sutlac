"""V56 exact 8-byte I/O ABI and literal-exit tests."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v55'))
import test_v55
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v56.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def main():
    test_v55.main()
    rng=random.Random(56056)
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';build(c)
        def compile_modes(s,extra=()):
            src.write_text(s);bins=[]
            for j,flags in enumerate((mode,mode+['--no-io-fast'],['--no-opt'])):
                ex=p/f'case{j}';ex.unlink(missing_ok=True)
                subprocess.run([c,src,'-o',ex,*flags,*extra],check=True);bins.append(ex)
            return bins
        def check(bins,data,status,wanted):
            nonlocal count
            for ex in bins:
                q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(status,wanted,b''),(data,q,status,wanted)
            count+=1
        for code in (0,1,74,76,255,256,MASK):
            bins=compile_modes(f'exit {code}\n')
            check(bins,b'',code&255,b'')
        for n in (1,2,3,5,9):
            names=list('abcdefghi')[:n]
            s=''.join(f'let {x}=input64\n' for x in names)+''.join(f'write64 {x}\n' for x in names[::-1])+'exit 0\n'
            bins=compile_modes(s)
            if '--no-opt' not in mode:
                assert bins[0].read_bytes()!=bins[1].read_bytes()
                if n>=2:assert bins[0].stat().st_size<bins[1].stat().st_size
            for _ in range(12):
                vals=[rng.getrandbits(64) for _ in names]
                data=struct.pack('<'+'Q'*n,*vals)
                check(bins,data,0,struct.pack('<'+'Q'*n,*vals[::-1]))
                for length in (0,1,7,len(data)-1):check(bins,data[:length],74,b'')
        # Live expression registers across READ, including stack spill.
        for depth in (0,1,4,5,6,12,24):
            expr='input64'
            for _ in range(depth):expr='a+('+expr+')'
            bins=compile_modes('let a=input64\nwrite64 '+expr+'\nwrite64 a\nexit 0\n')
            for _ in range(8):
                a,b=[rng.getrandbits(64) for _ in range(2)]
                check(bins,struct.pack('<QQ',a,b),0,struct.pack('<QQ',(a*depth+b)&MASK,a))
                check(bins,struct.pack('<Q',a),74,b'')
        bins=compile_modes('let n=input64\nlet i=0\nlet t=0\nwhile i<n\nset t=input64\nwrite64 t\nset i=i+1\nend\nexit 0\n')
        for n in (0,1,2,17):
            data=struct.pack('<Q',n)+bytes(range(8))*n
            check(bins,data,0,bytes(range(8))*n)
            if n:check(bins,data[:-1],74,bytes(range(8))*(n-1))
        bins=compile_modes('let a=input64\nwrite64 a\nexit 0\n')
        for ex in bins:
            with open('/dev/full','wb') as out:
                q=subprocess.run([ex],input=struct.pack('<Q',7),stdout=out,stderr=subprocess.PIPE,timeout=5)
                assert (q.returncode,q.stderr)==(74,b'')
        # Timed ABI remains exactly two u64 values; no timer-boundary fusion.
        bins=compile_modes('let n=input64\nlet t=n\nwrite64 t\nexit 0\n',('--bench-kernel',))
        for ex in bins:
            q=subprocess.run([ex],input=struct.pack('<Q',7),capture_output=True,timeout=5)
            assert q.returncode==0 and len(q.stdout)==16 and q.stdout[:8]==struct.pack('<Q',7)
        print('V56_IO_REPORT',count,'differential cases, /dev/full and timed ABI PASS')
if __name__=='__main__':main()
