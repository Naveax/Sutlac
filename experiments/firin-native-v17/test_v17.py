"""V17: inherited exact suite on the new binary, plus reduction/observability."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v16'))
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v17.c'),'-o',str(path)],check=True)
test_inherited.build=build
from test_v16 import main as inherited,transform
MASK=test_inherited.MASK
def main():
    inherited()
    rng=random.Random(17017)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp); c=p/'firin'; src=p/'case.stc'; exe=p/'case';build(c)
        def check(s,values,wanted,status=0):
            nonlocal count
            expected=(status,b''.join(struct.pack('<Q',v&MASK) for v in wanted),b'')
            for mode in (flags,flags+['--no-reduce'],['--no-opt']):
                src.write_text(s);exe.unlink(missing_ok=True)
                q=subprocess.run([c,src,'-o',exe,*mode],capture_output=True,timeout=5)
                assert q.returncode==0,(s,mode,q.stderr)
                q=subprocess.run([exe],input=b''.join(struct.pack('<Q',v&MASK) for v in values),capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==expected,(s,values,mode,q,expected)
            count+=1
        for k in range(128):
            length=rng.choice([1,2,7,31,32,33,65]);bound=rng.randrange(1,length+1)
            start=rng.randrange(8);end=rng.randrange(16)
            mul=rng.choice([0,1,2,3,MASK,1<<63,rng.getrandbits(64)])
            seed=rng.getrandbits(64);initial=rng.getrandbits(64)
            kind=k%4
            s=f'array a[{length}]\narray b[1]\nlet r=input64\nlet lim=input64\nlet i=0\nlet seed=input64\nlet t=input64\nwhile i<{length}\nset a[i]=seed+i\nset i=i+1\nend\nset b[0]=seed\nset i=777\nwhile r<lim\nset i=0\nwhile i<{bound}\nset a[i]=a[i]*{mul}+r\nset t=t+a[i]\nset i=i+1\nend\nset r=r+1\nend\nwrite64 t\nwrite64 r\nwrite64 i\nwrite64 b[0]\n'
            steps=max(0,end-start);arr=[(seed+j)&MASK for j in range(length)];total=initial
            for j in range(bound):
                arr[j],v=transform(mul,1,0,start,steps,arr[j]);total=(total+v)&MASK
            want=[total,max(start,end),bound if steps else 777,seed]
            if kind==1:
                s+='write64 a[0]\n';want.append(arr[0])
            elif kind==2:
                s+='if seed<1\nwrite64 a[0]\nend\n'
                if seed<1:want.append(arr[0])
            elif kind==3:
                s+='set a[0]=seed\nwrite64 a[0]\n';want.append(seed)
            check(s+'exit 0\n',[start,end,seed,initial],want)
        # Backedge through a later loop must retain array state across visits.
        s='array a[2]\nlet q=0\nlet r=0\nlet lim=3\nlet i=0\nlet t=0\nwhile q<2\nset r=0\nwhile r<lim\nset i=0\nwhile i<2\nset a[i]=a[i]*3+r\nset t=t+a[i]\nset i=i+1\nend\nset r=r+1\nend\nset q=q+1\nend\nwrite64 t\nexit 0\n'
        x,t=transform(3,1,0,0,3,0);_,u=transform(3,1,0,0,3,x)
        check(s,[],[2*(t+u)])
        # Later invalid write must still trap even if its array is dead.
        s='array a[2]\nlet r=0\nlet lim=2\nlet i=0\nlet t=0\nwhile r<lim\nset i=0\nwhile i<2\nset a[i]=a[i]*0+r\nset t=t+a[i]\nset i=i+1\nend\nset r=r+1\nend\nset a[2]=0\nexit 0\n'
        check(s,[],[],76)
        print(f'PASS {count} additional v17 differential cases')
if __name__=='__main__':main()
