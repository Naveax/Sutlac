"""Compact addressing and cached recurrence coefficients; cross-pass matrix."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v23'))
import test_v23
import test_inherited
from test_v16 import transform
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v24.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
def main():
    test_v23.main()
    rng=random.Random(24024)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(s,values,wanted,huge=False,smaller=False):
            nonlocal count
            expected=(0,b''.join(struct.pack('<Q',v&MASK) for v in wanted),b'')
            modes=[flags,flags+['--no-mem-opt'],flags+['--no-reg-direct'],flags+['--no-mem-opt','--no-reg-direct']]
            if not huge:modes.append(['--no-opt'])
            sizes=[]
            for mode in modes:
                src.write_text(s);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
                assert q.returncode==0,(s,mode,q.stderr)
                sizes.append(exe.stat().st_size)
                q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v&MASK) for v in values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==expected,(s,mode,q,expected)
            if smaller and '--no-opt' not in flags:assert sizes[0]<sizes[1],(s,sizes)
            count+=1
        # Exact failure from previous hosted V24 candidate: missing +CD in square.
        for rounds in (0,1,2,3,4,7,8,16,31,64):
            s=(R.parent/'firin-native-v16'/'array.stc').read_text()
            total=sum(transform(3,1,0,0,rounds,j*3+rounds)[1] for j in range(4096))
            check(s,[rounds],[total],smaller=True)
        for k in range(160):
            length=rng.choice([1,2,7,31,32,33,65,4096]);bound=rng.randrange(1,length+1)
            start=rng.randrange(8);end=rng.randrange(16)
            huge=k%8==0 and '--no-opt' not in flags
            if huge:start=rng.randrange(1<<32);end=MASK
            scale=rng.getrandbits(64);seed=rng.getrandbits(64);initial=rng.getrandbits(64)
            mul=rng.choice([0,1,3,MASK,1<<63,rng.getrandbits(64)])
            live=k%3==1;bias_kind=k%3
            s=f'array a[{length}]\nlet r=input64\nlet lim=input64\nlet i=0\nlet seed=input64\nlet t=input64\nwhile i<{length}\nset a[i]=i*{scale}-seed\nset i=i+1\nend\nwhile r<lim\nset i=0\nwhile i<{bound}\nset a[i]=a[i]*{mul}'
            b=1 if bias_kind==0 else 0
            bias=0 if bias_kind==0 else -seed if bias_kind==1 else 17
            s+=('+r' if bias_kind==0 else '-seed' if bias_kind==1 else '+17')
            s+=f'\nset t=t+a[i]\nset i=i+1\nend\nset r=r+1\nend\nwrite64 t\nwrite64 r\nwrite64 i\n'
            arr=[(j*scale-seed)&MASK for j in range(length)];total=initial
            steps=max(0,end-start)
            for j in range(bound):
                arr[j],v=transform(mul,b,bias,start,steps,arr[j]);total=(total+v)&MASK
            want=[total,max(start,end),bound if steps else length]
            if live:s+='write64 a[0]\n';want.append(arr[0])
            check(s+'exit 0\n',[start,end,seed,initial],want,huge,smaller=True)
        for depth in range(6,30):
            exp='a+b';v=7+9
            for j in range(depth):exp=f'a+({exp})';v+=7
            check(f'let a=input64\nlet b=input64\nwrite64 {exp}\nexit 0\n',[7,9],[v],smaller=True)
        print(f'PASS {count} additional v24 differential cases')
if __name__=='__main__':main()
