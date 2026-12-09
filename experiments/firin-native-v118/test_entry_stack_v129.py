"""R12 entry-stack buffer differential gate, no timing acceptance."""
import pathlib,random,subprocess,sys,tempfile
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'firin-native-v116'))
from test_v116 import build
BASE=['--auto-v109','--startup-v107']
OPT='--entry-stack-v129'
STATS=OPT+'-stats'
CASES=('let a=input64\nwrite64 a\nexit 0\n',
       'let a=input64\nlet b=input64\nwrite64 a+b\nwrite64 b\nexit 0\n',
       'let a=input64\nlet b=input64\nlet c=input64\nwrite64 (a^b)*c\nexit 0\n',
       'let a=input64\nwrite64 7\nwrite64 a\nexit a\n',
       'write64 7\nexit 0\n','exit 0\n',
       'let a=input64\nlet i=0\nwhile i<a\nset i=i+1\nend\nwrite64 i\nexit 0\n')
def main():
    rng=random.Random(129129);checks=equal=0
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp);cc=p/'cc';build(cc);src=p/'case.stc'
        def comp(label,flags,text):
            src.write_text(text);ex=p/label;ex.unlink(missing_ok=True)
            q=subprocess.run([cc,src,'-o',ex,*flags],capture_output=True,timeout=60)
            assert q.returncode==0,q.stderr
            return ex,q.stderr
        for i,text in enumerate(CASES):
            base,_=comp('base',BASE,text);ex,log=comp('new',[*BASE,OPT,STATS],text)
            assert f'V129_ENTRY_STACK sites={int(i<4)}'.encode() in log,log
            if i>=4:assert base.read_bytes()==ex.read_bytes();equal+=1
            for length in range(25):
                for _ in range(4):
                    data=rng.randbytes(length) if i!=6 else (length%8).to_bytes(8,'little')[:length]
                    a=subprocess.run([base],input=data,capture_output=True,timeout=5)
                    b=subprocess.run([ex],input=data,capture_output=True,timeout=5)
                    assert (a.returncode,a.stdout,a.stderr)==(b.returncode,b.stdout,b.stderr),(i,data,a,b)
                    checks+=1
            if i<4:
                for exe in (base,ex):
                    with open('/dev/full','wb') as f:
                        q=subprocess.run([exe],input=b'\0'*24,stdout=f,stderr=subprocess.PIPE,timeout=5)
                        assert q.returncode==74 and not q.stderr
                checks+=1
            for flags in (['--no-opt'],[*BASE,'--bench-kernel']):
                a,_=comp('a',flags,text);b,log=comp('b',[*flags,OPT,STATS],text)
                assert b'V129_ENTRY_STACK sites=0' in log and a.read_bytes()==b.read_bytes(),log
                equal+=1
        print('V129_ENTRY_STACK_NATIVE',checks,'PASS',equal,'byte_equal',flush=True)
if __name__=='__main__':main()
