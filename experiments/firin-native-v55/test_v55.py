"""V55 invariant array-cell hash oracle; no assumptions about hash collisions."""
import os,pathlib,random,struct,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v54'))
import test_v54
import test_inherited
def build(path):
    subprocess.run([os.environ.get('CC','cc'),*test_inherited.FLAGS,str(R/'firin_v55.c'),'-o',str(path)],check=True)
for name,module in list(sys.modules.items()):
    if name.startswith('test_') and hasattr(module,'build'):module.build=build
MASK=test_inherited.MASK
BASE='array a[16]\nlet n=input64\nlet k=input64\nlet v=input64\nlet i=input64\nlet t=input64\nset a[0]=v\n'
SUFFIX='write64 t\nwrite64 i\nwrite64 n\nwrite64 k\nwrite64 v\nwrite64 a[0]\nexit 0\n'
def scalar(t,k,m,count):
    for _ in range(count):t=((t^k)*m)&MASK
    return t
def main():
    test_v54.main()
    rng=random.Random(55055)
    flags=['--no-opt'] if os.getenv('FIRIN_NO_OPT') else ['--no-inline'] if os.getenv('FIRIN_NO_INLINE') else []
    bounded=huge=negative=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);c=p/'firin';build(c);src=p/'case.stc'
        for m in (0,1,2,6,24,45,81,1099511628211,1<<63,MASK-1,MASK):
            for ix in ('0','k','n'):
                src.write_text(BASE+f'while i<n\nset t=(t^a[{ix}])*{m}\nset i=i+1\nend\n'+SUFFIX)
                bins=[]
                for j,mode in enumerate((flags,flags+['--no-hash-loop'],flags+['--no-strength'],['--no-opt'])):
                    ex=p/f'case{j}';ex.unlink(missing_ok=True)
                    subprocess.run([c,src,'-o',ex,*mode],check=True);bins.append(ex)
                if '--no-opt' not in flags:assert bins[0].read_bytes()!=bins[1].read_bytes(),(m,ix)
                def check(start,end,k,v,big=False):
                    nonlocal bounded,huge
                    t=rng.getrandbits(64);count=max(0,end-start);index={'0':0,'k':k,'n':end}[ix];cell=v if index==0 else 0
                    status=76 if count and index>=16 else 0
                    if status:expected=b''
                    else:
                        if big:
                            if m==0:ans=0
                            elif m==1:ans=t^(cell if count&1 else 0)
                            elif m&1:assert cell in (0,1<<63);ans=(t*pow(m,count,1<<64))&MASK;ans^=cell if count&1 else 0
                            else:
                                ans=scalar(0,cell,m,64)
                                assert ans==scalar(MASK,cell,m,64)
                        else:ans=scalar(t,cell,m,count)
                        expected=struct.pack('<6Q',ans,max(start,end),end,k,v,v)
                    if big:
                        if '--no-opt' in flags:return
                        targets=bins[:1];huge+=1
                    else:targets=bins;bounded+=1
                    data=struct.pack('<5Q',end,k,v,start,t)
                    for ex in targets:
                        q=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                        assert (q.returncode,q.stdout,q.stderr)==(status,expected,b''),(m,ix,start,end,k,v,q,expected)
                for count in (0,1,2,3,4,7,63,64,127,128,129,513):
                    for k in (0,15,16):
                        check(0,count,k,rng.getrandbits(64))
                check(17,16,MASK,123);check(MASK-257,MASK,0,1<<63)
                for v in (0,1<<63):
                    check(0,MASK,0,v,True)
        for ix in ('i','t'):
            src.write_text(BASE+f'while i<n\nset t=(t^a[{ix}])*1099511628211\nset i=i+1\nend\n'+SUFFIX)
            bins=[]
            for j,mode in enumerate((flags,flags+['--no-hash-loop'])):
                ex=p/f'negative{j}';ex.unlink(missing_ok=True)
                subprocess.run([c,src,'-o',ex,*mode],check=True);bins.append(ex)
            assert bins[0].read_bytes()==bins[1].read_bytes(),ix
            negative+=1
    print('V55_HASH_REPORT',bounded,'bounded cases,',huge,'huge-count cases,',negative,'negative matches')
if __name__=='__main__':main()
