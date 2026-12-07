"""V19: virtual array proof and aggregate recurrence; inherited corpus."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v18'))
import test_v18
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v19.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
transform=test_v18.transform
def main():
    test_v18.main()
    rng=random.Random(19019)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';exe=p/'case';build(c)
        def check(s,values,wanted,virtual,status=0,huge=False):
            nonlocal count
            expected=(status,b''.join(struct.pack('<Q',v&MASK) for v in wanted),b'')
            modes=[flags,flags+['--no-virtual-array']]
            if not huge:modes.append(['--no-opt'])
            binaries=[]
            for mode in modes:
                src.write_text(s);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
                assert q.returncode==0,(s,mode,q.stderr)
                binaries.append(exe.read_bytes())
                q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v&MASK) for v in values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==expected,(s,values,mode,q,expected)
            if '--no-opt' not in flags:
                assert (binaries[0]!=binaries[1])==virtual,(s,virtual)
                if virtual:
                    # Fixed first instruction: sub rsp, imm32.
                    assert binaries[0][176:179]==b'\x48\x81\xec'
                    small=struct.unpack_from('<I',binaries[0],179)[0]
                    large=struct.unpack_from('<I',binaries[1],179)[0]
                    assert large-small==8*int(s.split('[')[1].split(']')[0]),(small,large)
            count+=1
        for k in range(144):
            length=rng.choice([1,2,7,31,32,33,65,4096]);bound=rng.randrange(1,length+1)
            start=rng.randrange(8);end=rng.randrange(16)
            huge=k%12==0 and '--no-opt' not in flags
            if huge:start=rng.randrange(1<<32);end=MASK
            scale=rng.getrandbits(64);seed=rng.getrandbits(64);initial=rng.getrandbits(64)
            mul=rng.choice([0,1,3,MASK,1<<63,rng.getrandbits(64)])
            kind=k%6
            declarations=f'array a[{length}]\n'
            if kind==3:declarations+='array b[1]\n'
            s=declarations+'let r=input64\nlet lim=input64\nlet i=0\nlet seed=input64\nlet t=input64\n'
            if kind==2:s+='let pre=a[0]\n'
            s+=f'while i<{length}\nset a[i]=i*{scale}-seed\nset i=i+1\nend\nwhile r<lim\nset i=0\nwhile i<{bound}\nset a[i]=a[i]*{mul}'
            bias_kind=k%3
            b=1 if bias_kind==0 else 0
            d=0 if bias_kind==0 else -seed if bias_kind==1 else 17
            s+=('+r' if bias_kind==0 else '-seed' if bias_kind==1 else '+17')
            s+=f'\nset t=t+a[i]\nset i=i+1\nend\nset r=r+1\nend\nwrite64 t\nwrite64 r\nwrite64 i\n'
            arr=[(j*scale-seed)&MASK for j in range(length)];total=initial
            steps=max(0,end-start)
            for j in range(bound):
                arr[j],v=transform(mul,b,d,start,steps,arr[j]);total=(total+v)&MASK
            want=[total,max(start,end),bound if steps else length]
            if kind==1:s+='write64 a[0]\n';want.append(arr[0])
            if kind==2:s+='write64 pre\n';want.append(0)
            if kind==3:s+='write64 b[0]\n';want.append(0)
            if kind==4:s+=f'set a[{length}]=0\n'
            check(s+'exit 0\n',[start,end,seed,initial],want,kind in (0,5),76 if kind==4 else 0,huge)
        print(f'PASS {count} additional v19 differential cases')
if __name__=='__main__':main()
