"""Fused initialization plus affine composition; exact native differential checks."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v17'))
import test_v17
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v18.c'),'-o',str(path)],check=True)
# Modules bind imported build functions at import time; replace every bound
# helper so the inherited corpus actually executes V18 rather than V17.
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
transform=test_v17.transform
def main():
    test_v17.main()
    rng=random.Random(18018)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(s,values,wanted,folded,status=0):
            nonlocal count
            expected=(status,b''.join(struct.pack('<Q',v&MASK) for v in wanted),b'')
            binaries=[]
            for mode in (flags,flags+['--no-init-fold'],['--no-opt']):
                src.write_text(s);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
                assert q.returncode==0,(s,mode,q.stderr)
                binaries.append(exe.read_bytes())
                q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v&MASK) for v in values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==expected,(s,values,mode,q,expected)
            if '--no-opt' not in flags:
                assert (binaries[0]!=binaries[1])==folded,(s,folded)
            count+=1
        for k in range(192):
            n=rng.choice([1,2,7,31,32,33,65]);bound=rng.randrange(1,n+1)
            start=rng.randrange(9);end=rng.randrange(16)
            if k%11==0:start=MASK-rng.randrange(8);end=MASK-rng.randrange(8)
            scale=rng.choice([0,1,3,MASK,1<<63,rng.getrandbits(64)])
            mul=rng.choice([0,1,3,MASK,1<<63,rng.getrandbits(64)])
            seed=rng.getrandbits(64);initial=rng.getrandbits(64)
            kind=k%8;local=k%3==0;sub=k%2==0
            bias=seed if local else rng.getrandbits(64)
            expr=f'i*{scale}'+('-' if sub else '+')+('seed' if local else str(bias))
            initial_i=1 if kind==4 else 0
            decl='input64' if kind==5 else str(initial_i)
            s=f'array a[{n}]\nlet r=input64\nlet lim=input64\nlet i={decl}\nlet seed=input64\nlet t=input64\nwhile i<{n}\nset a[i]={expr}\nset i=i+1\nend\nwhile r<lim\nset i=0\nwhile i<{bound}\nset a[i]=a[i]*{mul}+r\nset t=t+a[i]\nset i=i+1\nend\nset r=r+1\nend\nwrite64 t\nwrite64 r\nwrite64 i\n'
            arr=[0 if j<initial_i else (j*scale+(-bias if sub else bias))&MASK for j in range(n)]
            steps=max(0,end-start);total=initial
            for j in range(bound):
                arr[j],v=transform(mul,1,0,start,steps,arr[j]);total=(total+v)&MASK
            want=[total,max(start,end),bound if steps else n]
            if kind==1:s+='write64 a[0]\n';want.append(arr[0])
            if kind==2:s+='if seed<1\nwrite64 a[0]\nend\n';want+=([arr[0]] if seed<1 else [])
            if kind==3:s+=f'write64 a[{n-1}]\n';want.append(arr[-1])
            if kind==6:s+=f'set a[{n}]=0\n'
            values=[start,end,*([initial_i] if kind==5 else []),seed,initial]
            check(s+'exit 0\n',values,want,kind in (0,6,7),76 if kind==6 else 0)
        print(f'PASS {count} additional v18 differential cases')
if __name__=='__main__':main()
