"""V44 threshold guards and observable-local correctness."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v43'))
import test_v43
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v44.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
BASE='let n=input64\nlet a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet i=input64\nlet t=input64\nlet s=input64\n'
BODY='while i<n\nset t=(a*b)+(c*d)\nset s=s^t\nset a=a+1\nset c=c+1\nset i=i+1\nend\n'
SUFFIX='write64 t\nwrite64 s\nwrite64 a\nwrite64 b\nwrite64 c\nwrite64 d\nwrite64 i\nwrite64 n\nexit 0\n'
def flags(a,b,c):
    return [f'--pair-sse2-min={a}',f'--pair-avx2-min={b}',f'--pair-avx512-min={c}']
def main():
    test_v43.main()
    rng=random.Random(44044)
    count=0
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);compiler=p/'firin';src=p/'case.stc';build(compiler)
        src.write_text(BASE+BODY+SUFFIX)
        for j,(a,b,c) in enumerate([(1,8,16),(8,16,32),(16,64,128),(32,128,512),(64,256,1024),(64,64,64)]):
            for width in ([],['--avx2'],['--sse2'],['--no-vector']):
                ex=p/f't{j}-{len(width)}-{width[0] if width else "auto"}'
                subprocess.run([compiler,src,'-o',ex,*mode,*width,*flags(a,b,c)],check=True)
                for size in sorted({0,1,2,3,7,8,15,16,17,31,32,33,63,64,65,127,128,129,255,256,257,511,512,513,1023,1024,1025,a-1,a,a+1,b-1,b,b+1,c-1,c,c+1}):
                    start=rng.choice([0,7,MASK-size]);end=start+size
                    x,y,z,w,t,s=[rng.getrandbits(64) for _ in range(6)]
                    if size%7==0:w=(-y)&MASK
                    vals=[end,x,y,z,w,start,t,s]
                    for _ in range(size):
                        t=(x*y+z*w)&MASK;s^=t;x=(x+1)&MASK;z=(z+1)&MASK
                    q=subprocess.run([ex],input=struct.pack('<8Q',*vals),capture_output=True,timeout=5)
                    assert (q.returncode,q.stdout,q.stderr)==(0,struct.pack('<8Q',t,s,x,y,z,w,end,end),b''),(j,width,size,q)
                    count+=1
        bad=['--pair-sse2-min=0','--pair-avx2-min=7','--pair-avx512-min=15','--pair-sse2-min=-1','--pair-avx2-min=','--pair-avx512-min=1048577','--pair-sse2-min=9x','--pair-sse2-min=65','--pair-avx2-min=65','--pair-avx512-min=99999999999999999999999999']
        for j,opt in enumerate(bad):
            ex=p/f'bad{j}'
            q=subprocess.run([compiler,src,'-o',ex,opt],capture_output=True,timeout=5)
            assert q.returncode!=0 and not ex.exists(),(opt,q)
    print('V44_THRESHOLD_REPORT',count,'correctness checks,',len(bad),'invalid thresholds rejected')
if __name__=='__main__':main()
