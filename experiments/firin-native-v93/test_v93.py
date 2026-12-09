"""Native V93 reduction tests, with independent wrap/bounds oracle."""
import os,pathlib,random,re,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v92'))
import test_v92,test_inherited
MASK=(1<<64)-1
FLAGS=['--no-compose','--no-init-fold','--no-virtual-array']
def build(path):
    subprocess.run([os.getenv('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v93.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def fixture(length,op,fixed=False):
    return (f'array a[{length}]\nlet n=input64\nlet i=input64\nlet x=input64\nlet y=input64\nlet j=0\nlet t=7\n'
            f'while j<{length}\nset a[j]=((j*j)^x)+y\nset j=j+1\nend\n'
            f'while i<{length if fixed else "n"}\nset t=t{op}a[i]\nset i=i+1\nend\nwrite64 t\nexit 0\n')
def oracle(length,op,words,fixed=False):
    n,i,x,y=words;n=length if fixed else n;t=7
    if i<n and n>length:return 76,b'',b''
    for j in range(i,n):
        v=(((j*j)^x)+y)&MASK
        t=(t+v)&MASK if op=='+' else t^v
    return 0,struct.pack('<Q',t),b''
def main():
    test_v92.main()
    rng=random.Random(93093);checks=compiled=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc'
        def compile_one(source,label,opts):
            src.write_text(source);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([cc,src,'-o',ex,*FLAGS,*opts],capture_output=True)
            assert q.returncode==0,(label,q.stderr)
            return ex,q.stderr
        for length in (7,31,127,4096):
            for op in ('+','^'):
                for fixed in (False,True):
                    source=fixture(length,op,fixed);bins=[]
                    for label,opts in [('old',[]),('scalar',['--no-vector']),('new',['--simd-v93']),('sse',['--simd-v93','--sse2']),('avx',['--simd-v93','--avx2']),('low',['--simd-v93','--v93-sse2-min=2','--v93-avx2-min=4','--v93-avx512-min=8']),('high',['--simd-v93','--v93-sse2-min=8','--v93-avx2-min=32','--v93-avx512-min=128'])]:
                        ex,log=compile_one(source,label,[*opts,'--simd-v93-stats'])
                        if label not in ('old','scalar'):assert b'V93_SIMD' in log,(label,log)
                        bins.append(ex);compiled+=1
                    vals=sorted({0,1,2,3,4,5,7,8,9,15,16,17,31,32,33,63,64,65,length-1,length,length+1,MASK})
                    inputs=[(n,i) for n in vals for i in (0,1,max(0,n-1),n)]+[(rng.randrange(length+2),rng.randrange(length+2)) for _ in range(24)]
                    for n,i in inputs:
                        words=(n,i,rng.getrandbits(64),rng.getrandbits(64))
                        data=struct.pack('<4Q',*words);expected=oracle(length,op,words,fixed)
                        for ex in bins:
                            q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                            assert (q.returncode,q.stdout,q.stderr)==expected,(length,op,fixed,ex,words,q,expected)
                        checks+=1
                    for ex in bins:
                        q=subprocess.run([ex],input=b'x'*31,capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(74,b'',b'')
                    checks+=1
        src.write_text(fixture(127,'+'))
        for flags in (['--v93-sse2-min=1'],['--v93-avx2-min=3'],['--v93-avx512-min=7'],['--v93-sse2-min=100'],['--v93-avx512-min=abc']):
            q=subprocess.run([cc,src,'-o',p/'bad','--simd-v93',*flags],capture_output=True)
            assert q.returncode and b'SIMD threshold' in q.stderr,(flags,q.stderr)
        print('V93_NATIVE_REPORT',checks,'paired inputs PASS',compiled,'compiled',5,'invalid thresholds rejected',flush=True)
if __name__=='__main__':main()
