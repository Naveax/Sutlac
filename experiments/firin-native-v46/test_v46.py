"""V46 closed XOR progression; independent bounded and huge-count oracles."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v45'))
import test_v45
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v46.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
BASE='let n=input64\nlet a=input64\nlet b=input64\nlet c=input64\nlet d=input64\nlet i=input64\nlet t=input64\nlet s=input64\n'
BODY='while i<n\nset t=(a*b)+(c*d)\nset s=s^t\nset a=a+1\nset c=c+1\nset i=i+1\nend\n'
SUFFIX='write64 t\nwrite64 s\nwrite64 a\nwrite64 b\nwrite64 c\nwrite64 d\nwrite64 i\nwrite64 n\nexit 0\n'
def prefix(x):
    x&=MASK
    return (x,1,(x+1)&MASK,0)[x%4]
def closed(first,stride,count):
    if not count:return 0
    if not stride:return first if count%2 else 0
    if stride&(stride-1):
        first=(first+(count-1)*stride)&MASK
        stride=(-stride)&MASK
    assert stride and not stride&(stride-1)
    shift=stride.bit_length()-1
    q=first>>shift
    return (((prefix(q+count-1)^prefix(q-1))<<shift)&MASK)^((first&(stride-1)) if count%2 else 0)
def main():
    test_v45.main()
    rng=random.Random(46046)
    mode=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    count=huge=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';src=p/'case.stc';build(c);src.write_text(BASE+BODY+SUFFIX)
        bins=[]
        for j,flags in enumerate((mode,mode+['--no-pair-closed'],mode+['--no-vector'],mode+['--no-pair-loop'],['--no-opt'])):
            ex=p/f'case{j}';subprocess.run([c,src,'-o',ex,*flags],check=True);bins.append(ex)
        if '--no-opt' not in mode:assert bins[0].read_bytes()!=bins[1].read_bytes()
        def check(start,n,stride,large=False):
            nonlocal count,huge
            a,b,c0,t,s=[rng.getrandbits(64) for _ in range(5)]
            d=(stride-b)&MASK;end=start+n
            vals=struct.pack('<8Q',end,a,b,c0,d,start,t,s)
            first=(a*b+c0*d)&MASK
            if large:
                if '--no-opt' in mode:return
                wanted=(first+(n-1)*stride)&MASK,s^closed(first,stride,n),(a+n)&MASK,b,(c0+n)&MASK,d,end,end
                targets=bins[:1];huge+=1
            else:
                aa,cc,tt,ss=a,c0,t,s
                for _ in range(n):
                    tt=(aa*b+cc*d)&MASK;ss^=tt;aa=(aa+1)&MASK;cc=(cc+1)&MASK
                wanted=tt,ss,aa,b,cc,d,end,end;targets=bins;count+=1
            for exe in targets:
                q=subprocess.run([exe],input=vals,capture_output=True,timeout=5)
                assert (q.returncode,q.stdout,q.stderr)==(0,struct.pack('<8Q',*wanted),b''),(start,n,stride,exe,q,wanted)
        for shift in range(64):
            for stride in (1<<shift,(-(1<<shift))&MASK):
                for n in (0,1,3,16,127):
                    check(rng.choice([0,17,MASK-n]),n,stride)
                check(0,MASK,stride,True)
                check(17,(1<<48)+3,stride,True)
        for n in (0,1,2,3,127,256):check(0,n,0)
        check(0,MASK,0,True)
        for j in range(96):check(0,rng.randrange(257),rng.getrandbits(64))
    print('V46_CLOSED_REPORT',count,'bounded cases,',huge,'huge-count cases')
if __name__=='__main__':main()
