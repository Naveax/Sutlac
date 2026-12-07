"""V36 exact array consumer fusion: independent scalar oracle, zero-trip, fallback."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v32'))
import test_v32
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v36.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def main():
    test_v32.main()
    rng=random.Random(36036)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(s,values,wanted,changed):
            nonlocal count
            expected=(0,b''.join(struct.pack('<Q',v&MASK) for v in wanted),b'')
            blobs=[]
            for mode in (flags,flags+['--no-stream-live'],flags+['--no-virtual-array'],['--no-opt']):
                src.write_text(s);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
                assert q.returncode==0,(s,mode,q.stderr)
                blobs.append(exe.read_bytes())
                q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v&MASK) for v in values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==expected,(s,mode,q,expected)
            if '--no-opt' not in flags:assert (blobs[0]!=blobs[1])==changed,s
            count+=1
        for k in range(192):
            length=rng.choice([1,2,7,31,32,33,65,257,4096])
            start=rng.randrange(8);lim=rng.randrange(17);seed=rng.getrandbits(64);initial=rng.getrandbits(64)
            scale=rng.choice([0,1,3,MASK,rng.getrandbits(64)]);mul=rng.choice([0,1,3,MASK,rng.getrandbits(64)])
            factor=rng.choice([0,1,3,1099511628211,MASK]);minus=k%2
            bias='seed' if k%3 else 'lim'
            bv=seed if bias=='seed' else lim
            init=f'i*{scale}'+('-' if minus else '+')+bias
            update=f'a[i]*{mul}'+['+r','-r','+seed'][k%3]
            s=f'array a[{length}]\nlet r=input64\nlet lim=input64\nlet i=0\nlet seed=input64\nlet t=input64\nwhile i<{length}\nset a[i]={init}\nset i=i+1\nend\nwhile r<lim\nset i=0\nwhile i<{length}\nset a[i]={update}\nset t=t+a[i]\nset i=i+1\nend\nset r=r+1\nend\nset i=0\nwhile i<{length}\nset t=(t^a[i])*{factor}\nset i=i+1\nend\nwrite64 t\nwrite64 r\nwrite64 i\n'
            arr=[(i*scale+(-bv if minus else bv))&MASK for i in range(length)];total=initial
            for r in range(start,lim):
                for i,v in enumerate(arr):
                    arr[i]=(v*mul+[r,-r,seed][k%3])&MASK;total=(total+arr[i])&MASK
            for v in arr:total=((total^v)*factor)&MASK
            want=[total,max(start,lim),length];later=k%8==0
            if later:s+='write64 a[0]\n';want.append(arr[0])
            check(s+'exit 0\n',[start,lim,seed,initial],want,not later)
        print(f'PASS {count} additional v36 differential cases')
if __name__=='__main__':main()
