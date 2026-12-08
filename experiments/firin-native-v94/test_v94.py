"""V94 fused reductions: exact native differential, bounds, fallback, aliasing."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v93'))
import test_v93,test_inherited
MASK=(1<<64)-1
FLAGS=test_v93.FLAGS
def build(path):
    subprocess.run([os.getenv('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v94.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
def fixture(length,ops,same=True,adjacent=False,fixed=False,timed=False):
    other='a' if same else 'b'
    source=f'array a[{length}]\n'+('' if same else f'array b[{length}]\n')
    source+='let n=input64\nlet i=input64\nlet x=input64\nlet y=input64\nlet j=0\nlet t=7\nlet u=11\n'
    source+=f'while j<{length}\nset a[j]=((j*j)^x)+y\n'
    if not same:source+='set b[j]=((j*j)^y)+x\n'
    source+='set j=j+1\nend\n'
    bound=str(length) if fixed else 'n'
    if adjacent:source+='set i=0\n'
    source+=f'while i<{bound}\nset t=t{ops[0]}a[i]\n'
    if adjacent:source+=f'set i=i+1\nend\nset i=0\nwhile i<{bound}\n'
    source+=f'set u=u{ops[1]}{other}[i]\nset i=i+1\nend\n'
    if timed:source+='set t=t^u\nwrite64 t\n'
    else:source+='write64 t\nwrite64 u\nwrite64 i\n'
    return source+'exit 0\n'
def oracle(length,ops,same,adjacent,fixed,words,timed=False):
    n,i,x,y=words;n=length if fixed else n;i=0 if adjacent else i;t=7;u=11
    if i<n and n>length:return 76,b'',b''
    for j in range(i,n):
        a=(((j*j)^x)+y)&MASK;b=a if same else (((j*j)^y)+x)&MASK
        t=(t+a)&MASK if ops[0]=='+' else t^a
        u=(u+b)&MASK if ops[1]=='+' else u^b
    return 0,struct.pack('<Q',t^u) if timed else struct.pack('<3Q',t,u,max(i,n)),b''
def main():
    test_v93.main()
    rng=random.Random(94094);checks=compiled=0
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);cc=p/'firin';build(cc);src=p/'case.stc'
        def compile_one(source,label,opts):
            src.write_text(source);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([cc,src,'-o',ex,*FLAGS,*opts],capture_output=True)
            assert q.returncode==0,(label,q.stderr)
            return ex,q.stderr
        for length in (7,127,2048):
            for ops in ('++','+^','^+','^^'):
                for same in (True,False):
                    for adjacent in (False,True):
                        for fixed in (False,True):
                            source=fixture(length,ops,same,adjacent,fixed);bins=[]
                            for label,opts in [('ref',['--no-opt']),('old',['--simd-v93']),('new',['--fuse-v94']),('sse',['--fuse-v94','--sse2']),('avx',['--fuse-v94','--avx2']),('low',['--fuse-v94','--v93-sse2-min=2','--v93-avx2-min=4','--v93-avx512-min=8'])]:
                                ex,log=compile_one(source,label,[*opts,'--fuse-v94-stats'])
                                if label not in ('ref','old'):
                                    assert f'V94_FUSE adjacent={int(adjacent)} same_array={int(same)}'.encode() in log,(source,label,log)
                                bins.append(ex);compiled+=1
                            inputs=[(n,i) for n in sorted({0,1,2,4,7,8,15,16,31,32,63,64,65,length-1,length,length+1,MASK}) for i in (0,1,n)]
                            inputs.extend((rng.randrange(length+2),rng.randrange(length+2)) for _ in range(4))
                            for n,i in inputs:
                                words=(n,i,rng.getrandbits(64),rng.getrandbits(64));data=struct.pack('<4Q',*words);expected=oracle(length,ops,same,adjacent,fixed,words)
                                for ex in bins:
                                    q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                                    assert (q.returncode,q.stdout,q.stderr)==expected,(source,words,ex,q,expected)
                                checks+=1
        base=fixture(127,'+^',True,False,False)
        for source in (base.replace('set u=u^a[i]','set u=t^a[i]'),base.replace('set u=u^a[i]','set a[i]=u\nset u=u^a[i]'),base.replace('set u=u^a[i]','write64 t\nset u=u^a[i]')):
            ref,_=compile_one(source,'ref',['--no-opt'])
            ex,log=compile_one(source,'new',['--fuse-v94','--fuse-v94-stats'])
            assert b'V94_FUSE' not in log,(source,log)
            for n in (0,1,63,127,128):
                data=struct.pack('<4Q',n,0,rng.getrandbits(64),rng.getrandbits(64))
                a,b=[subprocess.run([x],input=data,capture_output=True,timeout=5) for x in (ref,ex)]
                assert (a.returncode,a.stdout,a.stderr)==(b.returncode,b.stdout,b.stderr)
                checks+=1
        print('V94_NATIVE_REPORT',checks,'paired inputs PASS',compiled,'compiled',3,'dependency/effect rejects',flush=True)
if __name__=='__main__':main()
