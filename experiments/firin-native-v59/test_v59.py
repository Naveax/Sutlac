"""V59 cold path placement and x45 restoration correctness."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v58'))
import test_v58
import test_v54
import test_v55
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v59.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def main():
    test_v58.main()
    rng=random.Random(59059)
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    checks=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';build(compiler);src=p/'case.stc'
        def binaries(source,variants):
            src.write_text(source);out=[]
            for j,v in enumerate(variants):
                ex=p/f'case{j}';ex.unlink(missing_ok=True)
                subprocess.run([compiler,src,'-o',ex,*mode,*v],check=True);out.append(ex)
            return out
        for opts in ([],['--no-vector'],['--sse2'],['--avx2'],['--no-pair-closed'],['--pair-sse2-min=8']):
            bins=binaries(test_v54.BASE+test_v54.BODY+test_v54.SUFFIX,[opts,opts+['--no-regression-fix']])
            for count in (0,1,7,8,127,20000,1048575,1048576,1048577,MASK):
                if count==MASK and '--no-opt' in mode:continue
                for stride in (0,22,0x9e3779b97f4a7c15,MASK-2):
                    a,b,c,t,s=[rng.getrandbits(64) for _ in range(5)];d=(stride-b)&MASK;start=MASK-count
                    first=(a*b+c*d)&MASK
                    wanted=((first+(count-1)*stride)&MASK if count else t,s^test_v54.xor_sum(count,first,stride),(a+count)&MASK,b,(c+count)&MASK,d,MASK,MASK)
                    data=struct.pack('<8Q',MASK,a,b,c,d,start,t,s)
                    for ex in bins:
                        q=subprocess.run([ex],input=data,capture_output=True,timeout=10)
                        assert (q.returncode,q.stdout,q.stderr)==(0,struct.pack('<8Q',*wanted),b''),(opts,count,stride,q)
                    checks+=1
        for opts in ([],['--no-super'],['--no-strength']):
            src_text=test_v55.BASE+'while i<n\nset t=(t^a[k])*45\nset i=i+1\nend\n'+test_v55.SUFFIX
            bins=binaries(src_text,[opts,opts+['--no-regression-fix'],opts+['--no-hash-loop']])
            for count in (0,1,3,4,127,128,513,20000):
                for key in (0,13,1<<63,MASK):
                    t=rng.getrandbits(64)
                    data=struct.pack('<5Q',count,0,key,0,t)
                    wanted=struct.pack('<6Q',test_v55.scalar(t,key,45,count),count,count,0,key,key)
                    for ex in bins:
                        q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(0,wanted,b''),(opts,count,key,q)
                    checks+=1
    print('V59_REGRESSION_REPORT',checks,'differential cases PASS')
if __name__=='__main__':main()
